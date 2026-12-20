"""
Message Service - Unified Messaging Layer

This service provides a unified interface for messaging operations,
abstracting the differences between Message (legacy) and ChatMessage (modern) models.

Architecture:
REST API → MessageService → Database
WebSocket → MessageService → Database
"""

import logging
from typing import Optional, Dict, List, Any, Union
from django.contrib.auth.models import User
from django.db import transaction, IntegrityError
from django.db.models import Q, F
from django.utils import timezone
from django.core.files.uploadedfile import UploadedFile
from django.core.exceptions import ValidationError

from .models import (
    # Modern chat models
    ChatMessage,
    ChatMessageAttachment,
    ChatMessageReaction,
    Conversation,
    ConversationParticipant,
    MessageReadStatus,
    MessageDraft,
    BlockedUser,
    GuestChatSession,
    # Legacy message models (for compatibility)
    Message,
    MessageAttachment,
    MessageReaction,
    # Property models
    Property,
    Hotel,
    Resort,
    PropertyOffer,
)

logger = logging.getLogger('properties')


def _announce(message: ChatMessage) -> None:
    """Broadcast a stored message to its room and notify the other participants.

    Runs after the message (and its attachments) is fully stored so every channel
    carries the same payload, and only once the surrounding transaction commits -
    broadcasting a row that later rolls back would show the receiver a message that
    is not in the database. Notification failures are logged, never raised.
    """
    def _deliver():
        try:
            from . import realtime
            realtime.broadcast_message_created(message)
        except Exception as exc:
            logger.warning(f"Realtime broadcast failed for message {message.message_id}: {exc}")
        try:
            from . import messaging_notifications
            messaging_notifications.dispatch_new_message(message)
        except Exception as exc:
            logger.warning(f"Notification dispatch failed for message {message.message_id}: {exc}")

    try:
        if transaction.get_connection('default').in_atomic_block:
            transaction.on_commit(_deliver)
            return
    except Exception:
        logger.exception('Could not register post-commit notification hook')
    _deliver()


def reactions_payload(message: ChatMessage) -> List[Dict[str, Any]]:
    """Reaction list for a message, reused by the API payload and WebSocket events."""
    cached = getattr(message, '_prefetched_objects_cache', {})
    reactions = cached.get('reactions')
    if reactions is None:
        reactions = list(message.reactions.select_related('user'))
    return [
        {
            'reaction_type': r.reaction_type,
            'emoji': r.get_emoji(),
            'user_id': r.user_id,
            'username': r.user.username if r.user else 'Unknown',
        }
        for r in reactions
    ]


def _card_image(instance) -> str:
    """Thumbnail URL for a shared card.

    Property exposes images only through get_main_image() (a URL string), while
    Hotel/Resort may carry a real FileField, so both shapes are accepted here.
    """
    image = getattr(instance, 'main_image', None)
    if image:
        return getattr(image, 'url', None) or str(image)
    getter = getattr(instance, 'get_main_image', None)
    if callable(getter):
        try:
            return getter() or ''
        except Exception:
            return ''
    return ''


def property_card_payload(prop) -> Dict[str, Any]:
    """Shared property card, used by the HTTP API and the WebSocket consumer."""
    return _share_card(
        prop,
        title=getattr(prop, 'display_title', None) or prop.title,
        location='، '.join(x for x in (prop.city, prop.governorate) if x) or prop.location,
        price=prop.price,
        image=_card_image(prop),
        url=f'/property/{prop.slug}/',
    )


def _price_of(instance):
    """First available price-ish field; Hotel/Resort/Property name them differently."""
    for field in ('price', 'price_range', 'min_price', 'price_per_night'):
        if hasattr(instance, field):
            return getattr(instance, field)
    return None


def hotel_card_payload(hotel) -> Dict[str, Any]:
    return _share_card(
        hotel,
        title=hotel.name,
        location='، '.join(x for x in (hotel.city, hotel.governorate) if x),
        price=_price_of(hotel),
        image=_card_image(hotel),
        url=f'/hotel/{hotel.slug}/',
    )


def resort_card_payload(resort) -> Dict[str, Any]:
    return _share_card(
        resort,
        title=resort.name,
        location='، '.join(x for x in (resort.city, resort.governorate) if x),
        price=_price_of(resort),
        image=_card_image(resort),
        url=f'/resort/{resort.slug}/',
    )


def serialize_chat_message(message: ChatMessage, for_user: Optional[User] = None) -> Dict[str, Any]:
    """Single payload shape used by the HTTP API and the WebSocket consumer.

    Keeping one serializer is what makes message status, attachments and shared
    cards render identically no matter how the message was sent.
    """
    data = {
        'id': str(message.message_id),
        'message_id': str(message.message_id),
        'client_message_id': str(message.client_message_id) if message.client_message_id else None,
        'conversation_id': str(message.conversation.conversation_id),
        'sender_id': message.sender_id,
        'sender_username': message.sender.username if message.sender else 'Unknown',
        'sender_name': (message.sender.get_full_name() or message.sender.username) if message.sender else 'Unknown',
        'message_type': message.message_type,
        'content': message.content,
        'created_at': message.created_at.isoformat(),
        'updated_at': message.updated_at.isoformat(),
        'time': message.created_at.strftime('%H:%M'),
        'is_edited': message.is_edited,
        'is_deleted': message.is_deleted,
        'is_recalled': message.is_recalled,
        'db_id': message.pk,
        'is_pinned': bool(message.is_pinned and (
            message.pinned_until is None or message.pinned_until > timezone.now())),
        'pinned_until': message.pinned_until.isoformat() if message.pinned_until else None,
        'pinned_at': message.pinned_at.isoformat() if getattr(message, 'pinned_at', None) else None,
        'pinned_by': message.pinned_by_id,
        'pinned_by_name': (message.pinned_by.username if message.pinned_by else None),
        'reply_to': str(message.reply_to.message_id) if message.reply_to else None,
        'property_id': message.property_id,
        'hotel_id': message.hotel_id,
        'resort_id': message.resort_id,
        'is_guest': message.guest_session_id is not None,
        'status': message.STATUS_SENT,
    }

    if message.guest_session_id:
        session = message.guest_session
        data['guest_name'] = session.guest_name
        data['sender_name'] = session.guest_name
        data['sender_username'] = session.guest_name
        data['guest_phone'] = session.guest_phone
    elif message.sender_id is None and message.message_type == ChatMessage.TYPE_SYSTEM:
        data['sender_name'] = 'النظام'
        data['sender_username'] = 'النظام'

    if message.status == ChatMessage.STATUS_READ or (
            for_user is not None and message.is_read_by_user(for_user)):
        data['status'] = ChatMessage.STATUS_READ
    elif message.delivered_at:
        data['status'] = ChatMessage.STATUS_DELIVERED
    else:
        data['status'] = message.status or ChatMessage.STATUS_SENT

    if for_user is not None:
        data['is_from_me'] = message.sender_id == for_user.id
        data['sent_by_me'] = data['is_from_me']

    attachments = getattr(message, '_prefetched_objects_cache', {}).get('attachments')
    if attachments is None:
        attachments = message.attachments.all()
    data['attachments'] = [
        {
            'id': a.id,
            'type': a.attachment_type,
            'name': a.file_name,
            'size': a.file_size,
            'url': a.file.url if a.file else None,
        }
        for a in attachments
    ]
    if data['attachments']:
        data['attachment'] = data['attachments'][0]

    data['reactions'] = reactions_payload(message)
    counts: Dict[str, int] = {}
    for reaction in data['reactions']:
        counts[reaction['reaction_type']] = counts.get(reaction['reaction_type'], 0) + 1
    data['reaction_counts'] = counts

    if message.property_id:
        data['property_data'] = property_card_payload(message.property)
    elif message.hotel_id:
        data['hotel_data'] = hotel_card_payload(message.hotel)
    elif message.resort_id:
        data['resort_data'] = resort_card_payload(message.resort)

    if message.offer_id and message.offer is not None:
        data['offer_data'] = _offer_card(message.offer, for_user)

    if message.document_id and message.document is not None:
        from .document_sharing import document_card_payload
        data['document_data'] = document_card_payload(message.document, for_user)

    return data


OFFER_STATUS_LABELS = {
    'pending': 'قيد المراجعة',
    'accepted': 'مقبول',
    'rejected': 'مرفوض',
    'countered': 'عرض مضاد',
    'expired': 'منتهي الصلاحية',
    'withdrawn': 'مسحوب',
}


def _offer_card(offer, for_user: Optional[User] = None) -> Dict[str, Any]:
    """بطاقة عرض سعر تُعرض داخل الماسنجر، مع الصلاحيات المحسوبة للمشاهد."""
    property_obj = offer.property_obj
    proposer = offer.proposer
    responder = offer.responder
    return {
        'id': offer.pk,
        'status': offer.status,
        'status_label': OFFER_STATUS_LABELS.get(offer.status, offer.status),
        'offered_price': str(offer.offered_price),
        'currency': offer.currency,
        'message': offer.message,
        'is_expired': offer.is_expired,
        'is_active': offer.is_active,
        'valid_until': offer.valid_until.isoformat() if offer.valid_until else None,
        'responded_at': offer.responded_at.isoformat() if offer.responded_at else None,
        'response_message': offer.response_message,
        'parent_offer_id': offer.parent_offer_id,
        'property': {
            'id': property_obj.pk,
            'title': getattr(property_obj, 'display_title', None) or property_obj.title,
            'url': f'/property/{property_obj.slug}/',
            'listing_price': str(property_obj.price),
        },
        'proposer_id': proposer.pk if proposer else None,
        'proposer_name': (proposer.get_full_name() or proposer.username) if proposer else '',
        'responder_id': responder.pk if responder else None,
        'can_respond': bool(for_user is not None and offer.can_respond(for_user)),
        'can_withdraw': bool(for_user is not None and offer.can_withdraw_by(for_user)),
        'created_at': offer.created_at.isoformat(),
    }


def _share_card(instance, title, location, price, image, url) -> Dict[str, Any]:
    return {
        'id': instance.pk,
        'display_title': title,
        'name': title,
        'location': location,
        'city': location,
        'price': price,
        'image': image,
        'url': url,
    }


class LegacyMessageAdapter:
    """
    Adapter for legacy Message model to provide compatibility
    with the new MessageService interface.

    This allows gradual migration from Message to ChatMessage.
    """
    @staticmethod
    def to_chat_message(legacy_message: Message) -> Optional[ChatMessage]:
        """
        Convert legacy Message to ChatMessage format

        Args:
            legacy_message: The legacy Message instance

        Returns:
            Dictionary representing ChatMessage format or None
        """
        if not legacy_message:
            return None

        return {
            'message_id': str(legacy_message.id),  # Use integer ID for legacy
            'conversation_id': str(legacy_message.conversation.conversation_id) if legacy_message.conversation else None,
            'sender_id': legacy_message.sender.id if legacy_message.sender else None,
            'sender_username': legacy_message.sender.username if legacy_message.sender else 'Unknown',
            'message_type': legacy_message.message_type,
            'content': legacy_message.content,
            'reply_to': legacy_message.reply_to.id if legacy_message.reply_to else None,
            'is_edited': False,  # Legacy doesn't track edits
            'edited_at': None,
            'is_deleted': legacy_message.is_deleted_by_sender or legacy_message.is_deleted_by_recipient,
            'deleted_at': legacy_message.deleted_at,
            'is_pinned': False,  # Legacy doesn't support pinning
            'created_at': legacy_message.created_at.isoformat(),
            'updated_at': legacy_message.updated_at.isoformat(),
            'is_legacy': True,  # Mark as legacy message
        }

    @staticmethod
    def from_chat_message_format(data: Dict) -> Dict:
        """
        Convert ChatMessage format to legacy Message format

        Args:
            data: ChatMessage format data

        Returns:
            Dictionary in legacy Message format
        """
        return {
            'id': data.get('message_id'),
            'conversation_id': data.get('conversation_id'),
            'sender_id': data.get('sender_id'),
            'message_type': data.get('message_type'),
            'content': data.get('content'),
            'reply_to_id': data.get('reply_to'),
            'is_read': data.get('is_read', False),
            'read_at': data.get('read_at'),
            'created_at': data.get('created_at'),
            'updated_at': data.get('updated_at'),
        }


class MessageServiceError(Exception):
    """Base exception for message service errors"""
    pass


class PermissionDeniedError(MessageServiceError):
    """Raised when user lacks permission"""
    pass


class MessageNotFoundError(MessageServiceError):
    """Raised when message is not found"""
    pass


class InvalidMessageTypeError(MessageServiceError):
    """Raised when message type is invalid"""
    pass


class MessageService:
    """
    Unified messaging service for handling all message operations.

    This service abstracts the complexity of having two message models
    (Message and ChatMessage) and provides a consistent interface.

    Primary Model: ChatMessage (modern, feature-rich)
    Legacy Model: Message (for backward compatibility)
    """

    # Message types (unified)
    TYPE_TEXT = 'text'
    TYPE_IMAGE = 'image'
    TYPE_VIDEO = 'video'
    TYPE_AUDIO = 'audio'
    TYPE_FILE = 'file'
    TYPE_LOCATION = 'location'
    TYPE_PROPERTY = 'property'
    TYPE_HOTEL = 'hotel'
    TYPE_RESORT = 'resort'
    TYPE_OFFER = 'offer'
    TYPE_DOCUMENT = 'document'
    TYPE_SYSTEM = 'system'

    MESSAGE_TYPES = [
        TYPE_TEXT, TYPE_IMAGE, TYPE_VIDEO, TYPE_AUDIO,
        TYPE_FILE, TYPE_LOCATION, TYPE_PROPERTY,
        TYPE_HOTEL, TYPE_RESORT, TYPE_OFFER, TYPE_DOCUMENT, TYPE_SYSTEM
    ]

    # Message status
    STATUS_SENT = 'sent'
    STATUS_DELIVERED = 'delivered'
    STATUS_READ = 'read'
    STATUS_FAILED = 'failed'

    # Reaction types
    REACTION_LIKE = 'like'
    REACTION_LOVE = 'love'
    REACTION_HAHA = 'haha'
    REACTION_WOW = 'wow'
    REACTION_SAD = 'sad'
    REACTION_ANGRY = 'angry'
    REACTION_CLAP = 'clap'

    REACTION_TYPES = [
        REACTION_LIKE, REACTION_LOVE, REACTION_HAHA,
        REACTION_WOW, REACTION_SAD, REACTION_ANGRY, REACTION_CLAP
    ]

    REACTION_EMOJIS = {
        REACTION_LIKE: '👍',
        REACTION_LOVE: '❤️',
        REACTION_HAHA: '😂',
        REACTION_WOW: '😮',
        REACTION_SAD: '😢',
        REACTION_ANGRY: '😡',
        REACTION_CLAP: '👏',
    }

    @staticmethod
    def validate_message_type(message_type: str) -> bool:
        """Validate message type"""
        return message_type in MessageService.MESSAGE_TYPES

    @staticmethod
    def validate_reaction_type(reaction_type: str) -> bool:
        """Validate reaction type"""
        return reaction_type in MessageService.REACTION_TYPES

    @staticmethod
    def check_conversation_access(user: User, conversation: Conversation) -> bool:
        """
        Check if user has access to conversation

        Args:
            user: The user to check
            conversation: The conversation to check access for

        Returns:
            True if user has access, False otherwise
        """
        if not conversation.participants.filter(id=user.id).exists():
            return False

        # Check if user is blocked by any participant
        if BlockedUser.objects.filter(
            blocker__in=conversation.participants.all(),
            blocked=user
        ).exists():
            return False

        return True

    @staticmethod
    def check_message_edit_permission(user: User, message: ChatMessage) -> bool:
        """
        Check if user can edit the message

        Args:
            user: The user to check
            message: The message to check

        Returns:
            True if user can edit, False otherwise
        """
        # Only sender can edit
        if message.sender != user:
            return False

        # Check if message is too old to edit (24 hours)
        time_since_creation = timezone.now() - message.created_at
        if time_since_creation.total_seconds() > 86400:  # 24 hours
            return False

        return True

    @staticmethod
    def check_message_delete_permission(user: User, message: ChatMessage) -> bool:
        """
        Check if user can delete the message

        Args:
            user: The user to check
            message: The message to check

        Returns:
            True if user can delete, False otherwise
        """
        # Only sender can delete
        if message.sender != user:
            return False

        # Check if message is too old to delete (24 hours)
        time_since_creation = timezone.now() - message.created_at
        if time_since_creation.total_seconds() > 86400:  # 24 hours
            return False

        return True

    @staticmethod
    @transaction.atomic
    def send_message(
        sender: User,
        conversation: Conversation,
        message_type: str,
        content: str = '',
        reply_to: Optional[ChatMessage] = None,
        property_obj: Optional[Property] = None,
        hotel: Optional[Hotel] = None,
        resort: Optional[Resort] = None,
        offer: Optional[PropertyOffer] = None,
        document=None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        location_name: str = '',
        metadata: Optional[Dict[str, Any]] = None,
        client_message_id: Optional[str] = None
    ) -> ChatMessage:
        """
        Send a new message

        Args:
            sender: The user sending the message
            conversation: The conversation to send to
            message_type: Type of message (text, image, etc.)
            content: Message content
            reply_to: Message to reply to (optional)
            property_obj: Property to share (optional)
            hotel: Hotel to share (optional)
            resort: Resort to share (optional)
            latitude: Location latitude (optional)
            longitude: Location longitude (optional)
            location_name: Location name (optional)
            metadata: Additional metadata (optional)

        Returns:
            Created ChatMessage instance

        Raises:
            PermissionDeniedError: If user lacks access
            InvalidMessageTypeError: If message type is invalid
        """
        # Validate message type
        if not MessageService.validate_message_type(message_type):
            raise InvalidMessageTypeError(f"Invalid message type: {message_type}")

        # Check conversation access
        if not MessageService.check_conversation_access(sender, conversation):
            raise PermissionDeniedError("User does not have access to this conversation")

        # Validate reply_to
        if reply_to:
            if reply_to.conversation != conversation:
                raise PermissionDeniedError("Cannot reply to message from different conversation")
            if reply_to.is_deleted:
                raise PermissionDeniedError("Cannot reply to deleted message")

        # Create message — idempotent on (conversation, sender, client_message_id)
        import uuid as _uuid
        parsed_client_id = None
        if client_message_id:
            try:
                parsed_client_id = _uuid.UUID(str(client_message_id))
            except (ValueError, AttributeError, TypeError):
                parsed_client_id = None

        if parsed_client_id is not None:
            existing = ChatMessage.objects.filter(
                conversation=conversation,
                sender=sender,
                client_message_id=parsed_client_id,
            ).first()
            if existing:
                logger.info(
                    f"Duplicate send suppressed: client_message_id={parsed_client_id} "
                    f"already created message {existing.message_id}"
                )
                return existing

        try:
            with transaction.atomic():
                message = ChatMessage.objects.create(
                    conversation=conversation,
                    sender=sender,
                    message_type=message_type,
                    content=content,
                    reply_to=reply_to,
                    property=property_obj,
                    hotel=hotel,
                    resort=resort,
                    offer=offer,
                    document=document,
                    client_message_id=parsed_client_id,
                )
        except IntegrityError:
            existing = ChatMessage.objects.filter(
                conversation=conversation, sender=sender, client_message_id=parsed_client_id
            ).first() if parsed_client_id is not None else None
            if existing:
                logger.info(
                    f"Duplicate send suppressed (race): client_message_id={parsed_client_id} "
                    f"already created message {existing.message_id}"
                )
                return existing
            raise

        # Update conversation timestamp
        conversation.last_message_at = timezone.now()
        conversation.save()

        logger.info(
            f"Message sent: {message.message_id} by {sender.username} "
            f"in conversation {conversation.conversation_id}"
        )

        # Clear the sender's draft now that the message is stored
        try:
            MessageDraft.objects.filter(user=sender, conversation=conversation).delete()
        except Exception as exc:
            logger.warning(f"Draft cleanup failed: {exc}")

        # Real-time broadcast + notifications (failures never break messaging)
        _announce(message)

        return message

    @staticmethod
    def send_guest_message(guest_session: GuestChatSession, content: str) -> ChatMessage:
        """Store a message written by an anonymous guest on their own thread.

        A guest has no User row, so the message keeps ``sender=None`` and is bound
        to the session instead - the broker stays the only participant and replies
        through the normal :meth:`send_message` path.
        """
        conversation = guest_session.conversation
        if not guest_session.is_active:
            raise MessageServiceError('Guest session is no longer active')
        if not conversation.is_active:
            raise MessageServiceError('Conversation is not active')

        with transaction.atomic():
            message = ChatMessage.objects.create(
                conversation=conversation,
                sender=None,
                guest_session=guest_session,
                message_type=ChatMessage.TYPE_TEXT,
                content=content,
            )
            conversation.last_message_at = timezone.now()
            conversation.save(update_fields=['last_message_at', 'updated_at'])
            GuestChatSession.objects.filter(pk=guest_session.pk).update(
                message_count=F('message_count') + 1)

        _announce(message)
        return message

    @staticmethod
    @transaction.atomic
    def edit_message(
        user: User,
        message: ChatMessage,
        new_content: str
    ) -> ChatMessage:
        """
        Edit an existing message

        Args:
            user: The user editing the message
            message: The message to edit
            new_content: New message content

        Returns:
            Updated ChatMessage instance

        Raises:
            PermissionDeniedError: If user lacks permission
            MessageNotFoundError: If message is not found
        """
        # Check permission
        if not MessageService.check_message_edit_permission(user, message):
            raise PermissionDeniedError("User does not have permission to edit this message")

        # Update message
        message.edit(new_content)

        try:
            from . import realtime
            realtime.broadcast_message_updated(message)
        except Exception as exc:
            logger.warning(f"Realtime broadcast failed for edit {message.message_id}: {exc}")

        logger.info(
            f"Message edited: {message.message_id} by {user.username}"
        )

        return message

    @staticmethod
    @transaction.atomic
    def delete_message(
        user: User,
        message: ChatMessage,
        delete_for_everyone: bool = False
    ) -> bool:
        """
        Delete a message (soft delete)

        Args:
            user: The user deleting the message
            message: The message to delete
            delete_for_everyone: If True, delete for all participants

        Returns:
            True if successful

        Raises:
            PermissionDeniedError: If user lacks permission
            MessageNotFoundError: If message is not found
        """
        # Check permission
        if not MessageService.check_message_delete_permission(user, message):
            raise PermissionDeniedError("User does not have permission to delete this message")

        # Soft delete
        message.soft_delete()

        try:
            from . import realtime
            realtime.broadcast_message_deleted(message)
        except Exception as exc:
            logger.warning(f"Realtime broadcast failed for delete {message.message_id}: {exc}")

        logger.info(
            f"Message deleted: {message.message_id} by {user.username} "
            f"(for everyone: {delete_for_everyone})"
        )

        return True

    @staticmethod
    @transaction.atomic
    def mark_as_delivered(message: ChatMessage) -> bool:
        """
        Mark message as delivered

        Args:
            message: The message to mark as delivered

        Returns:
            True if successful
        """
        message.mark_as_delivered()
        logger.info(f"Message marked as delivered: {message.message_id}")
        return True

    @staticmethod
    @transaction.atomic
    def mark_as_read(user: User, message: ChatMessage) -> bool:
        """
        Mark message as read by user

        Args:
            user: The user reading the message
            message: The message to mark as read

        Returns:
            True if successful
        """
        # Check if user is in conversation
        if not message.conversation.participants.filter(id=user.id).exists():
            raise PermissionDeniedError("User is not a participant in this conversation")

        # Create or update read status
        MessageReadStatus.objects.get_or_create(
            message=message,
            user=user,
            defaults={'read_at': timezone.now()}
        )

        try:
            from . import realtime
            realtime.broadcast_read_receipt(message, user)
        except Exception as exc:
            logger.warning(f"Realtime broadcast failed for read receipt: {exc}")

        logger.info(
            f"Message marked as read: {message.message_id} by {user.username}"
        )

        return True

    @staticmethod
    @transaction.atomic
    def mark_conversation_as_read(user: User, conversation: Conversation) -> int:
        """
        Mark all messages in conversation as read for user

        Args:
            user: The user reading the conversation
            conversation: The conversation to mark as read

        Returns:
            Number of messages marked as read
        """
        # Check access
        if not MessageService.check_conversation_access(user, conversation):
            raise PermissionDeniedError("User does not have access to this conversation")

        # Get unread messages
        unread_messages = conversation.chat_messages.filter(
            ~Q(read_by=user)
        ).exclude(sender=user)

        count = 0
        for message in unread_messages:
            MessageService.mark_as_read(user, message)
            count += 1

        logger.info(
            f"Conversation marked as read: {conversation.conversation_id} "
            f"by {user.username} ({count} messages)"
        )

        return count

    @staticmethod
    @transaction.atomic
    def reply_message(
        sender: User,
        conversation: Conversation,
        reply_to: ChatMessage,
        content: str
    ) -> ChatMessage:
        """
        Reply to a message

        Args:
            sender: The user sending the reply
            conversation: The conversation
            reply_to: The message to reply to
            content: Reply content

        Returns:
            Created ChatMessage instance

        Raises:
            PermissionDeniedError: If user lacks permission
            MessageNotFoundError: If reply_to message is not found
        """
        return MessageService.send_message(
            sender=sender,
            conversation=conversation,
            message_type=MessageService.TYPE_TEXT,
            content=content,
            reply_to=reply_to
        )

    @staticmethod
    @transaction.atomic
    def forward_message(
        sender: User,
        message: ChatMessage,
        target_conversations: List[Conversation]
    ) -> List[ChatMessage]:
        """
        Forward a message to multiple conversations

        Args:
            sender: The user forwarding the message
            message: The message to forward
            target_conversations: List of conversations to forward to

        Returns:
            List of created ChatMessage instances

        Raises:
            PermissionDeniedError: If user lacks permission
        """
        forwarded_messages = []

        for conversation in target_conversations:
            # Check access
            if not MessageService.check_conversation_access(sender, conversation):
                logger.warning(
                    f"User {sender.username} cannot forward to "
                    f"conversation {conversation.conversation_id}"
                )
                continue

            # Create forwarded message
            forwarded = ChatMessage.objects.create(
                conversation=conversation,
                sender=sender,
                message_type=message.message_type,
                content=message.content,
                property=message.property,
                hotel=message.hotel,
                resort=message.resort,
            )

            forwarded_messages.append(forwarded)
            _announce(forwarded)

        logger.info(
            f"Message {message.message_id} forwarded by {sender.username} "
            f"to {len(forwarded_messages)} conversations"
        )

        return forwarded_messages

    @staticmethod
    @transaction.atomic
    def add_reaction(
        user: User,
        message: ChatMessage,
        reaction_type: str
    ) -> bool:
        """
        Add or update reaction to message

        Args:
            user: The user adding the reaction
            message: The message to react to
            reaction_type: Type of reaction (like, love, etc.)

        Returns:
            True if successful

        Raises:
            InvalidMessageTypeError: If reaction type is invalid
            PermissionDeniedError: If user lacks access
        """
        # Validate reaction type
        if not MessageService.validate_reaction_type(reaction_type):
            raise InvalidMessageTypeError(f"Invalid reaction type: {reaction_type}")

        # Check access
        if not message.conversation.participants.filter(id=user.id).exists():
            raise PermissionDeniedError("User is not a participant in this conversation")

        # Validate reaction type
        valid_reactions = [choice[0] for choice in ChatMessageReaction.REACTION_CHOICES]
        if reaction_type not in valid_reactions:
            raise ValidationError("Invalid reaction type")

        # One reaction per user per message (unique_together), so switching emoji is an
        # update - creating a second row would raise IntegrityError and 500 the request.
        existing_reaction = ChatMessageReaction.objects.filter(
            message=message,
            user=user
        ).first()

        if existing_reaction and existing_reaction.reaction_type == reaction_type:
            existing_reaction.delete()
            action = "removed"
        else:
            if existing_reaction:
                existing_reaction.reaction_type = reaction_type
                existing_reaction.save(update_fields=['reaction_type'])
            else:
                ChatMessageReaction.objects.create(
                    message=message,
                    user=user,
                    reaction_type=reaction_type
                )
            action = "added"
            try:
                from .messaging_notifications import dispatch_reaction
                dispatch_reaction(message, user, reaction_type, 'added')
            except Exception as exc:
                logger.error(f"Reaction notification dispatch failed: {exc}")

        try:
            from . import realtime
            realtime.broadcast_reaction(message, user, action, reactions_payload(message))
        except Exception as exc:
            logger.warning(f"Realtime broadcast failed for reaction: {exc}")

        logger.info(
            f"Reaction {action}: {reaction_type} by {user.username} "
            f"to message {message.message_id}"
        )

        return action

    @staticmethod
    @transaction.atomic
    def remove_reaction(
        user: User,
        message: ChatMessage
    ) -> bool:
        """
        Remove user's reaction from message

        Args:
            user: The user removing the reaction
            message: The message to remove reaction from

        Returns:
            True if successful
        """
        # Remove all reactions by this user for this message
        deleted_count, _ = ChatMessageReaction.objects.filter(
            message=message,
            user=user
        ).delete()

        logger.info(
            f"Reaction removed by {user.username} from message {message.message_id} "
            f"({deleted_count} reactions deleted)"
        )

        return True

    @staticmethod
    @transaction.atomic
    def send_attachment(
        sender: User,
        conversation: Conversation,
        attachment_type: str,
        file: UploadedFile,
        file_name: str,
        file_size: int,
        duration: Optional[int] = None,
        mime_type: Optional[str] = None
    ) -> ChatMessage:
        """
        Send a file attachment

        Args:
            sender: The user sending the attachment
            conversation: The conversation
            attachment_type: Type of attachment (image, video, audio, file)
            file: The uploaded file
            file_name: Original file name
            file_size: File size in bytes
            duration: Duration for audio/video (optional)
            mime_type: MIME type (optional)

        Returns:
            Created ChatMessage instance

        Raises:
            PermissionDeniedError: If user lacks access
            InvalidMessageTypeError: If attachment type is invalid
        """
        # Validate attachment type
        valid_types = [MessageService.TYPE_IMAGE, MessageService.TYPE_VIDEO,
                      MessageService.TYPE_AUDIO, MessageService.TYPE_FILE]
        if attachment_type not in valid_types:
            raise InvalidMessageTypeError(f"Invalid attachment type: {attachment_type}")

        # Check access
        if not MessageService.check_conversation_access(sender, conversation):
            raise PermissionDeniedError("User does not have access to this conversation")

        # Create message with attachment
        message = ChatMessage.objects.create(
            conversation=conversation,
            sender=sender,
            message_type=attachment_type,
            content=file_name,
        )

        # Create attachment record
        ChatMessageAttachment.objects.create(
            message=message,
            attachment_type=attachment_type,
            file=file,
            file_name=file_name,
            file_size=file_size,
            file_type=mime_type,
            duration=duration
        )

        # Update conversation timestamp
        conversation.last_message_at = timezone.now()
        conversation.save()

        logger.info(
            f"Attachment sent: {attachment_type} by {sender.username} "
            f"in conversation {conversation.conversation_id}"
        )

        # Announce after the attachment row exists so the payload carries the file.
        _announce(message)

        return message

    @staticmethod
    @transaction.atomic
    def send_files(
        sender: User,
        conversation: Conversation,
        files: List[tuple]
    ) -> ChatMessage:
        """Store a single message carrying several attachments, announced once.

        ``files`` is a list of ``(attachment_type, UploadedFile)`` pairs the caller has
        already validated. One message keeps a multi-file paste as one bubble for the
        receiver, and a single announcement avoids duplicate delivery in the room.
        """
        valid_types = [MessageService.TYPE_IMAGE, MessageService.TYPE_VIDEO,
                       MessageService.TYPE_AUDIO, MessageService.TYPE_FILE]

        if not files:
            raise InvalidMessageTypeError("No files provided")
        for attachment_type, _file in files:
            if attachment_type not in valid_types:
                raise InvalidMessageTypeError(f"Invalid attachment type: {attachment_type}")

        if not MessageService.check_conversation_access(sender, conversation):
            raise PermissionDeniedError("User does not have access to this conversation")

        message = ChatMessage.objects.create(
            conversation=conversation,
            sender=sender,
            message_type=MessageService.TYPE_FILE,
            content=f'📎 {len(files)} ملف',
        )

        for attachment_type, file in files:
            ChatMessageAttachment.objects.create(
                message=message,
                attachment_type=attachment_type,
                file=file,
                file_name=file.name,
                file_size=file.size,
                file_type=file.content_type,
            )

        conversation.last_message_at = timezone.now()
        conversation.save()

        logger.info(
            f"{len(files)} attachment(s) sent by {sender.username} "
            f"in conversation {conversation.conversation_id}"
        )

        _announce(message)

        return message

    @staticmethod
    @transaction.atomic
    def share_property(
        sender: User,
        conversation: Conversation,
        property_obj: Property
    ) -> ChatMessage:
        """
        Share a property in conversation

        Args:
            sender: The user sharing the property
            conversation: The conversation
            property_obj: The property to share

        Returns:
            Created ChatMessage instance

        Raises:
            PermissionDeniedError: If user lacks access
        """
        return MessageService.send_message(
            sender=sender,
            conversation=conversation,
            message_type=MessageService.TYPE_PROPERTY,
            content=f"Shared property: {property_obj.display_title}",
            property_obj=property_obj
        )

    @staticmethod
    @transaction.atomic
    def share_hotel(
        sender: User,
        conversation: Conversation,
        hotel: Hotel
    ) -> ChatMessage:
        """
        Share a hotel in conversation

        Args:
            sender: The user sharing the hotel
            conversation: The conversation
            hotel: The hotel to share

        Returns:
            Created ChatMessage instance

        Raises:
            PermissionDeniedError: If user lacks access
        """
        return MessageService.send_message(
            sender=sender,
            conversation=conversation,
            message_type=MessageService.TYPE_HOTEL,
            content=f"Shared hotel: {hotel.name}",
            hotel=hotel
        )

    @staticmethod
    @transaction.atomic
    def share_resort(
        sender: User,
        conversation: Conversation,
        resort: Resort
    ) -> ChatMessage:
        """
        Share a resort in conversation

        Args:
            sender: The user sharing the resort
            conversation: The conversation
            resort: The resort to share

        Returns:
            Created ChatMessage instance

        Raises:
            PermissionDeniedError: If user lacks access
        """
        return MessageService.send_message(
            sender=sender,
            conversation=conversation,
            message_type=MessageService.TYPE_RESORT,
            content=f"Shared resort: {resort.name}",
            resort=resort
        )

    @staticmethod
    @transaction.atomic
    def send_offer_card(
        sender: User,
        conversation: Conversation,
        offer: PropertyOffer,
        content: str = ''
    ) -> ChatMessage:
        """
        Post a price-offer card into a conversation and bind the offer to it.
        """
        if offer.conversation_id != conversation.pk:
            offer.conversation = conversation
            offer.save(update_fields=['conversation'])

        return MessageService.send_message(
            sender=sender,
            conversation=conversation,
            message_type=MessageService.TYPE_OFFER,
            content=content or f"عرض سعر: {offer.offered_price} {offer.currency}",
            offer=offer,
        )

    @staticmethod
    def record_offer_event(offer: PropertyOffer, actor: Optional[User], text: str) -> Optional[ChatMessage]:
        """Append a system line documenting an offer event; never raises."""
        conversation = offer.conversation
        if conversation is None or actor is None:
            return None
        try:
            if not MessageService.check_conversation_access(actor, conversation):
                return None
            return MessageService.send_message(
                sender=actor,
                conversation=conversation,
                message_type=MessageService.TYPE_SYSTEM,
                content=text,
            )
        except Exception as exc:
            logger.warning(f"Offer event not recorded in chat: {exc}")
            return None

    @staticmethod
    def get_unread_count(user: User, conversation: Conversation) -> int:
        """
        Get unread message count for user in conversation

        Args:
            user: The user
            conversation: The conversation

        Returns:
            Number of unread messages
        """
        return conversation.chat_messages.exclude(
            read_by=user
        ).exclude(sender=user).count()

    @staticmethod
    def get_conversation_messages(
        conversation: Conversation,
        user: User,
        limit: int = 50,
        before: Optional[str] = None
    ) -> List[ChatMessage]:
        """
        Get messages from conversation with pagination

        Args:
            conversation: The conversation
            user: The user requesting messages
            limit: Maximum number of messages to return
            before: Get messages before this message_id (cursor pagination)

        Returns:
            List of ChatMessage instances

        Raises:
            PermissionDeniedError: If user lacks access
        """
        # Check access
        if not MessageService.check_conversation_access(user, conversation):
            raise PermissionDeniedError("User does not have access to this conversation")

        # Build queryset
        queryset = conversation.chat_messages.filter(is_deleted=False)

        # Cursor pagination
        if before:
            queryset = queryset.filter(message_id__lt=before)

        # Order and limit
        queryset = queryset.order_by('-created_at')[:limit]

        return list(queryset)

    @staticmethod
    def search_messages(
        user: User,
        query: str,
        conversation: Optional[Conversation] = None
    ) -> List[ChatMessage]:
        """
        Search messages by content

        Args:
            user: The user searching
            query: Search query
            conversation: Optional conversation to limit search to

        Returns:
            List of matching ChatMessage instances
        """
        from django.db.models import Q

        # Build base queryset
        queryset = ChatMessage.objects.filter(
            conversation__participants=user
        ).filter(is_deleted=False)

        # Limit to specific conversation if provided
        if conversation:
            queryset = queryset.filter(conversation=conversation)

        # Search in content
        queryset = queryset.filter(content__icontains=query)

        return list(queryset.order_by('-created_at')[:50])


class MessageServiceCompatibility:
    """
    Compatibility layer for legacy Message model operations.

    This provides methods to work with the legacy Message model
    while the system transitions to ChatMessage.
    """

    @staticmethod
    @transaction.atomic
    def send_legacy_message(
        sender: User,
        recipient: User,
        message_type: str,
        content: str = '',
        conversation: Optional[Conversation] = None
    ) -> Message:
        """
        Send a legacy message using the old Message model

        Args:
            sender: The user sending the message
            recipient: The user receiving the message
            message_type: Type of message
            content: Message content
            conversation: Optional conversation

        Returns:
            Created Message instance
        """
        message = Message.objects.create(
            conversation=conversation,
            sender=sender,
            recipient=recipient,
            message_type=message_type,
            content=content,
            status=Message.STATUS_SENT
        )

        logger.info(
            f"Legacy message sent: {message.id} from {sender.username} to {recipient.username}"
        )

        return message

    @staticmethod
    def get_legacy_messages(user: User, limit: int = 50) -> List[Message]:
        """
        Get legacy messages for a user

        Args:
            user: The user
            limit: Maximum number of messages

        Returns:
            List of Message instances
        """
        return list(
            Message.objects.filter(
                Q(sender=user) | Q(recipient=user)
            ).order_by('-created_at')[:limit]
        )

    @staticmethod
    def migrate_to_chat_message(legacy_message: Message) -> Optional[ChatMessage]:
        """
        Migrate a legacy Message to ChatMessage

        Args:
            legacy_message: The legacy Message to migrate

        Returns:
            Created ChatMessage instance or None
        """
        # Check if conversation exists
        if not legacy_message.conversation:
            logger.warning(f"Legacy message {legacy_message.id} has no conversation, skipping migration")
            return None

        # Create ChatMessage
        chat_message = ChatMessage.objects.create(
            conversation=legacy_message.conversation,
            sender=legacy_message.sender,
            message_type=legacy_message.message_type,
            content=legacy_message.content,
            reply_to=None,  # Will need to handle reply_to migration separately
        )

        logger.info(
            f"Migrated legacy message {legacy_message.id} to ChatMessage {chat_message.message_id}"
        )

        return chat_message
