"""
Chat System API Views
Real-time messaging system views using Django REST Framework
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.core.exceptions import ValidationError
from django.http import Http404
from django.contrib.auth.models import User
from django.db.models import Q, F
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from datetime import timedelta

from .models import (
    Conversation, ConversationParticipant, ChatMessage,
    MessageReadStatus, ChatMessageAttachment, MessageReport,
    ChatSettings, BlockedUser, ScheduledMessage, MessageDraft
)
from .serializers import (
    ConversationSerializer, ConversationParticipantSerializer,
    ChatMessageSerializer, ChatMessageAttachmentSerializer,
    MessageReportSerializer, ChatSettingsSerializer,
    BlockedUserSerializer, CreateConversationSerializer,
    SendMessageSerializer, UserSerializer
)
from .permissions import can_access_dashboard
from .message_service import MessageService, MessageServiceError


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def user_list(request):
    """Get list of users for creating conversations"""
    users = User.objects.filter(is_active=True).exclude(id=request.user.id)
    serializer = UserSerializer(users, many=True)
    return Response(serializer.data)


class ConversationViewSet(viewsets.ModelViewSet):
    """ViewSet for managing conversations"""
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        """Accept either the int PK or the conversation UUID.

        The chat UI polls /api/conversations/<uuid>/messages/, while other callers pass
        the numeric PK; the router's <pk> segment was resolved against `id`, so UUID
        lookups raised "Field 'id' expected a number".
        """
        import uuid

        value = str(self.kwargs['pk']).strip()
        qs = self.filter_queryset(self.get_queryset())
        if value.isdigit():
            obj = qs.filter(id=int(value)).first()
        else:
            try:
                uuid.UUID(value)
            except ValueError:
                raise Http404("Unrecognized conversation identifier")
            obj = qs.filter(conversation_id=value).first()
        if obj is None:
            raise Http404("Conversation not found")
        self.check_object_permissions(self.request, obj)
        return obj
    
    def get_queryset(self):
        """Get conversations for the current user"""
        user = self.request.user
        return Conversation.objects.filter(
            participants=user
        ).select_related('created_by').prefetch_related('participants_info__user')
    
    def perform_create(self, serializer):
        """Create a new conversation"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=False, methods=['post'])
    def create_conversation(self, request):
        """Create a new conversation with participants"""
        serializer = CreateConversationSerializer(data=request.data)
        if serializer.is_valid():
            data = serializer.validated_data
            
            # Create conversation
            conversation = Conversation.objects.create(
                conversation_type=data['conversation_type'],
                name=data.get('name', ''),
                description=data.get('description', ''),
                created_by=request.user
            )
            
            # Add participants
            participant_ids = data['participant_ids']
            # Include the creator
            if request.user.id not in participant_ids:
                participant_ids.append(request.user.id)
            
            for user_id in participant_ids:
                try:
                    user = User.objects.get(id=user_id)
                    role = ConversationParticipant.ROLE_ADMIN if user == request.user else ConversationParticipant.ROLE_MEMBER
                    ConversationParticipant.objects.create(
                        conversation=conversation,
                        user=user,
                        role=role
                    )
                except User.DoesNotExist:
                    continue
            
            return Response(
                ConversationSerializer(conversation, context={'request': request}).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        """Mark all messages in conversation as read using MessageService"""
        conversation = self.get_object()

        try:
            count = MessageService.mark_conversation_as_read(request.user, conversation)
        except MessageServiceError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response({'status': 'marked as read', 'count': count})
    
    @action(detail=True, methods=['post'])
    def archive(self, request, pk=None):
        """Archive a conversation"""
        conversation = self.get_object()
        conversation.is_archived = True
        conversation.save()
        return Response({'status': 'archived'})
    
    @action(detail=True, methods=['post'])
    def unarchive(self, request, pk=None):
        """Unarchive a conversation"""
        conversation = self.get_object()
        conversation.is_archived = False
        conversation.save()
        return Response({'status': 'unarchived'})
    
    @action(detail=True, methods=['post'])
    def pin(self, request, pk=None):
        """Pin a conversation"""
        participant = get_object_or_404(
            ConversationParticipant,
            conversation=pk,
            user=request.user
        )
        participant.is_pinned = True
        participant.save()
        return Response({'status': 'pinned'})
    
    @action(detail=True, methods=['post'])
    def unpin(self, request, pk=None):
        """Unpin a conversation"""
        participant = get_object_or_404(
            ConversationParticipant,
            conversation=pk,
            user=request.user
        )
        participant.is_pinned = False
        participant.save()
        return Response({'status': 'unpinned'})
    
    @action(detail=True, methods=['post'])
    def mute(self, request, pk=None):
        """Mute a conversation"""
        participant = get_object_or_404(
            ConversationParticipant,
            conversation=pk,
            user=request.user
        )
        participant.is_muted = True
        participant.save()
        return Response({'status': 'muted'})
    
    @action(detail=True, methods=['post'])
    def unmute(self, request, pk=None):
        """Unmute a conversation"""
        participant = get_object_or_404(
            ConversationParticipant,
            conversation=pk,
            user=request.user
        )
        participant.is_muted = False
        participant.save()
        return Response({'status': 'unmuted'})
    
    @action(detail=True, methods=['post'])
    def add_participant(self, request, pk=None):
        """Add a participant to the conversation"""
        conversation = self.get_object()
        user_id = request.data.get('user_id')
        
        if not user_id:
            return Response(
                {'error': 'user_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = User.objects.get(id=user_id)
            # Check if user is already a participant
            if conversation.participants.filter(id=user_id).exists():
                return Response(
                    {'error': 'User is already a participant'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            ConversationParticipant.objects.create(
                conversation=conversation,
                user=user,
                role=ConversationParticipant.ROLE_MEMBER
            )
            
            return Response({'status': 'participant added'})
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def remove_participant(self, request, pk=None):
        """Remove a participant from the conversation"""
        conversation = self.get_object()
        user_id = request.data.get('user_id')
        
        if not user_id:
            return Response(
                {'error': 'user_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            participant = ConversationParticipant.objects.get(
                conversation=conversation,
                user_id=user_id
            )
            participant.delete()
            return Response({'status': 'participant removed'})
        except ConversationParticipant.DoesNotExist:
            return Response(
                {'error': 'Participant not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['get'])
    def messages(self, request, pk=None):
        """Get messages for a conversation"""
        conversation = self.get_object()
        messages = conversation.chat_messages.filter(
            is_deleted=False
        ).select_related('sender', 'guest_session').prefetch_related('attachments')
        
        # Pagination
        page = self.paginate_queryset(messages)
        if page is not None:
            serializer = ChatMessageSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        
        serializer = ChatMessageSerializer(messages, many=True, context={'request': request})
        return Response(serializer.data)


class ChatMessageViewSet(viewsets.ModelViewSet):
    """ViewSet for managing chat messages"""
    serializer_class = ChatMessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Get messages for conversations the user is part of"""
        user = self.request.user
        conversation_id = self.request.query_params.get('conversation_id')
        
        if conversation_id:
            return ChatMessage.objects.filter(
                conversation_id=conversation_id,
                conversation__participants=user
            ).select_related('sender', 'guest_session').prefetch_related('attachments')

        return ChatMessage.objects.filter(
            conversation__participants=user
        ).select_related('sender', 'guest_session').prefetch_related('attachments')
    
    def perform_create(self, serializer):
        """Create a new message"""
        conversation = serializer.validated_data['conversation']
        
        # Check if user is a participant
        if not conversation.participants.filter(id=self.request.user.id).exists():
            raise permissions.PermissionDenied("You are not a participant in this conversation")
        
        # Check if user is blocked
        if BlockedUser.objects.filter(
            blocker__in=conversation.participants.all(),
            blocked=self.request.user
        ).exists():
            raise permissions.PermissionDenied("You are blocked by a participant")
        
        serializer.save(sender=self.request.user)
        
        # Update conversation's last_message_at
        conversation.last_message_at = timezone.now()
        conversation.save()
    
    @action(detail=False, methods=['post'])
    def send_message(self, request):
        """Send a new message using MessageService"""
        serializer = SendMessageSerializer(data=request.data)
        if serializer.is_valid():
            data = serializer.validated_data

            try:
                conversation = Conversation.objects.get(
                    conversation_id=data['conversation_id']
                )
            except Conversation.DoesNotExist:
                return Response(
                    {'error': 'Conversation not found'},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Handle reply_to
            reply_to = None
            if data.get('reply_to_message_id'):
                try:
                    reply_to = ChatMessage.objects.get(
                        message_id=data['reply_to_message_id']
                    )
                except ChatMessage.DoesNotExist:
                    pass

            # Use MessageService to send message
            try:
                message = MessageService.send_message(
                    sender=request.user,
                    conversation=conversation,
                    message_type=data['message_type'],
                    content=data.get('content', ''),
                    reply_to=reply_to
                )
            except MessageServiceError as e:
                return Response(
                    {'error': str(e)},
                    status=status.HTTP_400_BAD_REQUEST
                )

            return Response(
                ChatMessageSerializer(message, context={'request': request}).data,
                status=status.HTTP_201_CREATED
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        """Mark a message as read using MessageService"""
        message = self.get_object()

        try:
            MessageService.mark_as_read(request.user, message)
        except MessageServiceError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response({'status': 'marked as read'})

    @action(detail=True, methods=['post'])
    def edit(self, request, pk=None):
        """Edit a message using MessageService"""
        message = self.get_object()

        new_content = request.data.get('content')
        if not new_content:
            return Response(
                {'error': 'content is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            message = MessageService.edit_message(
                user=request.user,
                message=message,
                new_content=new_content
            )
        except MessageServiceError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_403_FORBIDDEN
            )

        return Response(
            ChatMessageSerializer(message, context={'request': request}).data
        )

    @action(detail=True, methods=['post'])
    def delete(self, request, pk=None):
        """Delete a message (soft delete) using MessageService"""
        message = self.get_object()

        delete_for_everyone = request.data.get('delete_for_everyone', False)

        try:
            MessageService.delete_message(
                user=request.user,
                message=message,
                delete_for_everyone=delete_for_everyone
            )
        except MessageServiceError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_403_FORBIDDEN
            )

        return Response({'status': 'deleted'})
    
    @action(detail=True, methods=['post'])
    def pin(self, request, pk=None):
        """Pin a message, optionally with an expiry (ISO datetime in expires_at)"""
        message = self.get_object()
        from .scheduled_messaging import pin_message
        expires_at = request.data.get('expires_at')
        until = None
        if expires_at:
            from django.utils.dateparse import parse_datetime
            until = parse_datetime(str(expires_at))
            if until is None:
                return Response({'error': 'expires_at غير صالح'}, status=status.HTTP_400_BAD_REQUEST)
            if timezone.is_naive(until):
                until = timezone.make_aware(until)
        if not pin_message(request.user, message, until=until):
            return Response({'error': 'لا تملك صلاحية التثبيت'}, status=status.HTTP_403_FORBIDDEN)
        return Response({'status': 'pinned', 'pinned_until': until.isoformat() if until else None})

    @action(detail=True, methods=['post'])
    def unpin(self, request, pk=None):
        """Unpin a message"""
        message = self.get_object()
        from .scheduled_messaging import unpin_message
        unpin_message(message)
        return Response({'status': 'unpinned'})

    @action(detail=True, methods=['post'])
    def unsend(self, request, pk=None):
        """Undo-send within the recall window"""
        message = self.get_object()
        from .scheduled_messaging import undo_send
        if message.sender_id != request.user.id:
            return Response({'error': 'يمكن للمرسل فقط التراجع عن الإرسال'}, status=status.HTTP_403_FORBIDDEN)
        if undo_send(request.user, message):
            return Response({'status': 'recalled'})
        return Response({'error': 'انتهت مهلة التراجع عن الإرسال'}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def remind(self, request, pk=None):
        """Set a reply reminder on a received message"""
        message = self.get_object()
        minutes = request.data.get('minutes', 60)
        try:
            minutes = int(minutes)
        except (TypeError, ValueError):
            return Response({'error': 'minutes يجب أن يكون رقماً'}, status=status.HTTP_400_BAD_REQUEST)
        if minutes < 1 or minutes > 7 * 24 * 60:
            return Response({'error': 'المدة يجب أن تكون بين دقيقة وأسبوع'}, status=status.HTTP_400_BAD_REQUEST)
        message.remind_at = timezone.now() + timedelta(minutes=minutes)
        message.reminder_sent = False
        message.save(update_fields=['remind_at', 'reminder_sent', 'updated_at'])
        return Response({'status': 'reminder_set', 'remind_at': message.remind_at.isoformat()})

    @action(detail=True, methods=['post'])
    def reply(self, request, pk=None):
        """Reply to a message using MessageService"""
        message = self.get_object()
        content = request.data.get('content')

        if not content:
            return Response(
                {'error': 'content is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            reply = MessageService.reply_message(
                sender=request.user,
                conversation=message.conversation,
                reply_to=message,
                content=content
            )
        except MessageServiceError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            ChatMessageSerializer(reply, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['post'])
    def forward(self, request, pk=None):
        """Forward a message to other conversations using MessageService"""
        message = self.get_object()
        conversation_ids = request.data.get('conversation_ids', [])

        if not conversation_ids:
            return Response(
                {'error': 'conversation_ids is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Get target conversations
        target_conversations = []
        for conv_id in conversation_ids:
            try:
                conv = Conversation.objects.get(conversation_id=conv_id)
                if MessageService.check_conversation_access(request.user, conv):
                    target_conversations.append(conv)
            except Conversation.DoesNotExist:
                continue

        try:
            forwarded = MessageService.forward_message(
                sender=request.user,
                message=message,
                target_conversations=target_conversations
            )
        except MessageServiceError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response({
            'status': 'forwarded',
            'count': len(forwarded),
            'messages': ChatMessageSerializer(forwarded, many=True, context={'request': request}).data
        })

    @action(detail=True, methods=['post'])
    def add_reaction(self, request, pk=None):
        """Add reaction to message using MessageService"""
        message = self.get_object()
        reaction_type = request.data.get('reaction_type')

        if not reaction_type:
            return Response(
                {'error': 'reaction_type is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            MessageService.add_reaction(request.user, message, reaction_type)
        except MessageServiceError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response({'status': 'reaction added'})

    @action(detail=True, methods=['post'])
    def remove_reaction(self, request, pk=None):
        """Remove reaction from message using MessageService"""
        message = self.get_object()

        try:
            MessageService.remove_reaction(request.user, message)
        except MessageServiceError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response({'status': 'reaction removed'})

    @action(detail=True, methods=['post'])
    def share_property(self, request, pk=None):
        """Share a property in conversation using MessageService"""
        message = self.get_object()
        property_id = request.data.get('property_id')

        if not property_id:
            return Response(
                {'error': 'property_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            from .models import Property
            property_obj = Property.objects.get(id=property_id)
        except Property.DoesNotExist:
            return Response(
                {'error': 'Property not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            shared = MessageService.share_property(
                sender=request.user,
                conversation=message.conversation,
                property_obj=property_obj
            )
        except MessageServiceError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            ChatMessageSerializer(shared, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['post'])
    def share_hotel(self, request, pk=None):
        """Share a hotel in conversation using MessageService"""
        message = self.get_object()
        hotel_id = request.data.get('hotel_id')

        if not hotel_id:
            return Response(
                {'error': 'hotel_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            from .models import Hotel
            hotel = Hotel.objects.get(id=hotel_id)
        except Hotel.DoesNotExist:
            return Response(
                {'error': 'Hotel not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            shared = MessageService.share_hotel(
                sender=request.user,
                conversation=message.conversation,
                hotel=hotel
            )
        except MessageServiceError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            ChatMessageSerializer(shared, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['post'])
    def share_resort(self, request, pk=None):
        """Share a resort in conversation using MessageService"""
        message = self.get_object()
        resort_id = request.data.get('resort_id')

        if not resort_id:
            return Response(
                {'error': 'resort_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            from .models import Resort
            resort = Resort.objects.get(id=resort_id)
        except Resort.DoesNotExist:
            return Response(
                {'error': 'Resort not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            shared = MessageService.share_resort(
                sender=request.user,
                conversation=message.conversation,
                resort=resort
            )
        except MessageServiceError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            ChatMessageSerializer(shared, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=['get'])
    def search(self, request):
        """Search messages by content using MessageService"""
        query = request.query_params.get('q', '')
        conversation_id = request.query_params.get('conversation_id')

        if not query:
            return Response(
                {'error': 'Query parameter "q" is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Get conversation if specified
        conversation = None
        if conversation_id:
            try:
                conversation = Conversation.objects.get(conversation_id=conversation_id)
            except Conversation.DoesNotExist:
                return Response(
                    {'error': 'Conversation not found'},
                    status=status.HTTP_404_NOT_FOUND
                )

        try:
            messages = MessageService.search_messages(
                user=request.user,
                query=query,
                conversation=conversation
            )
        except MessageServiceError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            ChatMessageSerializer(messages, many=True, context={'request': request}).data
        )


class MessageAttachmentViewSet(viewsets.ModelViewSet):
    """ViewSet for managing message attachments"""
    serializer_class = ChatMessageAttachmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Get attachments for messages in user's conversations"""
        user = self.request.user
        return ChatMessageAttachment.objects.filter(
            message__conversation__participants=user
        ).select_related('message')
    
    def perform_create(self, serializer):
        """Create a new attachment"""
        message = serializer.validated_data['message']
        
        # Check if user is the sender
        if message.sender != self.request.user:
            raise permissions.PermissionDenied("You can only add attachments to your own messages")
        
        serializer.save()


class MessageReportViewSet(viewsets.ModelViewSet):
    """ViewSet for managing message reports"""
    serializer_class = MessageReportSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Get reports based on user role"""
        user = self.request.user
        
        # Admins can see all reports
        if can_access_dashboard(user):
            return MessageReport.objects.all().select_related(
                'reporter', 'reported_user', 'message', 'reviewed_by'
            )
        
        # Regular users can only see their own reports
        return MessageReport.objects.filter(
            reporter=user
        ).select_related('reported_user', 'message', 'reviewed_by')
    
    def perform_create(self, serializer):
        """Create a new report"""
        serializer.save(reporter=self.request.user)
    
    @action(detail=True, methods=['post'])
    def review(self, request, pk=None):
        """Review a report (admin only)"""
        if not can_access_dashboard(request.user):
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        report = self.get_object()
        notes = request.data.get('notes', '')
        report.mark_as_reviewed(request.user, notes)
        return Response({'status': 'reviewed'})
    
    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """Resolve a report (admin only)"""
        if not can_access_dashboard(request.user):
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        report = self.get_object()
        notes = request.data.get('notes', '')
        report.resolve(request.user, notes)
        return Response({'status': 'resolved'})
    
    @action(detail=True, methods=['post'])
    def dismiss(self, request, pk=None):
        """Dismiss a report (admin only)"""
        if not can_access_dashboard(request.user):
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        report = self.get_object()
        notes = request.data.get('notes', '')
        report.dismiss(request.user, notes)
        return Response({'status': 'dismissed'})


class ChatSettingsViewSet(viewsets.ModelViewSet):
    """ViewSet for managing chat settings"""
    serializer_class = ChatSettingsSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Get settings for the current user"""
        return ChatSettings.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        """Create settings for the user"""
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def my_settings(self, request):
        """Get current user's chat settings"""
        settings, created = ChatSettings.objects.get_or_create(
            user=request.user
        )
        serializer = ChatSettingsSerializer(settings, context={'request': request})
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def block_user(self, request):
        """Block a user"""
        user_id = request.data.get('user_id')
        if not user_id:
            return Response(
                {'error': 'user_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user_to_block = User.objects.get(id=user_id)
            settings, _ = ChatSettings.objects.get_or_create(user=request.user)
            settings.block_user(user_to_block)
            return Response({'status': 'user blocked'})
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=False, methods=['post'])
    def unblock_user(self, request):
        """Unblock a user"""
        user_id = request.data.get('user_id')
        if not user_id:
            return Response(
                {'error': 'user_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user_to_unblock = User.objects.get(id=user_id)
            settings = ChatSettings.objects.get(user=request.user)
            settings.unblock_user(user_to_unblock)
            return Response({'status': 'user unblocked'})
        except ChatSettings.DoesNotExist:
            return Response(
                {'error': 'Settings not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class BlockedUserViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing blocked users"""
    serializer_class = BlockedUserSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Get users blocked by the current user"""
        return BlockedUser.objects.filter(
            blocker=self.request.user
        ).select_related('blocked')


def _get_conversation_or_404(conversation_id, user):
    """Fetch a conversation the user participates in, or return an error Response."""
    try:
        conversation = Conversation.objects.get(conversation_id=conversation_id)
    except (Conversation.DoesNotExist, ValidationError, ValueError):
        return None
    if not conversation.participants.filter(id=user.id).exists():
        return None
    return conversation


def _scheduled_message_dict(item):
    return {
        'id': item.id,
        'conversation_id': str(item.conversation.conversation_id),
        'content': item.content,
        'message_type': item.message_type,
        'scheduled_at': item.scheduled_at.isoformat(),
        'status': item.status,
        'created_at': item.created_at.isoformat(),
        'created_message_id': str(item.created_message.message_id) if item.created_message_id else None,
    }


@api_view(['GET', 'POST'])
@permission_classes([permissions.IsAuthenticated])
def scheduled_messages_api(request):
    """List or create scheduled messages for the current user."""
    from .scheduled_messaging import schedule_message

    if request.method == 'GET':
        qs = ScheduledMessage.objects.filter(
            sender=request.user
        ).select_related('conversation')
        conversation_id = request.query_params.get('conversation_id')
        if conversation_id:
            qs = qs.filter(conversation__conversation_id=conversation_id)
        status_filter = request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
        return Response({'success': True,
                         'scheduled': [_scheduled_message_dict(i) for i in qs.order_by('scheduled_at')[:100]]})

    conversation = _get_conversation_or_404(request.data.get('conversation_id'), request.user)
    if conversation is None:
        return Response({'error': 'المحادثة غير موجودة أو لست مشاركاً فيها'},
                        status=status.HTTP_404_NOT_FOUND)

    scheduled_at = parse_datetime(str(request.data.get('scheduled_at', '')))
    if scheduled_at is None:
        return Response({'error': 'scheduled_at غير صالح (ISO 8601 مطلوب)'},
                        status=status.HTTP_400_BAD_REQUEST)

    reply_to = None
    reply_to_id = request.data.get('reply_to_message_id')
    if reply_to_id:
        reply_to = ChatMessage.objects.filter(
            message_id=reply_to_id, conversation=conversation
        ).first()

    try:
        item = schedule_message(
            user=request.user,
            conversation=conversation,
            content=request.data.get('content', ''),
            scheduled_at=scheduled_at,
            reply_to=reply_to,
            idempotency_key=request.data.get('idempotency_key'),
        )
    except ValidationError as exc:
        return Response({'error': exc.messages if exc.messages else [str(exc)]},
                        status=status.HTTP_400_BAD_REQUEST)

    return Response({'success': True, 'scheduled': _scheduled_message_dict(item)},
                    status=status.HTTP_201_CREATED)


@api_view(['PATCH', 'DELETE'])
@permission_classes([permissions.IsAuthenticated])
def scheduled_message_detail_api(request, pk):
    """Reschedule (PATCH) or cancel (DELETE) a pending scheduled message."""
    item = ScheduledMessage.objects.filter(pk=pk, sender=request.user).select_related('conversation').first()
    if item is None:
        return Response({'error': 'غير موجودة'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'DELETE':
        if item.cancel():
            return Response({'success': True, 'status': 'cancelled'})
        return Response({'error': 'لا يمكن الإلغاء بعد بدء الإرسال'},
                        status=status.HTTP_400_BAD_REQUEST)

    # PATCH — reschedule, only while pending
    if item.status != ScheduledMessage.STATUS_PENDING:
        return Response({'error': 'لا يمكن تعديل رسالة غير بانتظار الإرسال'},
                        status=status.HTTP_400_BAD_REQUEST)
    new_at = parse_datetime(str(request.data.get('scheduled_at', '')))
    if new_at is None:
        return Response({'error': 'scheduled_at غير صالح'}, status=status.HTTP_400_BAD_REQUEST)
    if timezone.is_naive(new_at):
        new_at = timezone.make_aware(new_at, timezone.get_current_timezone())
    now = timezone.now()
    if new_at <= now or new_at > now + timedelta(days=30):
        return Response({'error': 'وقت الجدولة يجب أن يكون مستقبلاً وخلال 30 يوماً'},
                        status=status.HTTP_400_BAD_REQUEST)
    content = request.data.get('content')
    ScheduledMessage.objects.filter(pk=item.pk, status=ScheduledMessage.STATUS_PENDING).update(
        scheduled_at=new_at,
        **({'content': content.strip()} if content and content.strip() else {}),
    )
    item.refresh_from_db()
    return Response({'success': True, 'scheduled': _scheduled_message_dict(item)})


@api_view(['GET', 'POST', 'DELETE'])
@permission_classes([permissions.IsAuthenticated])
def message_draft_api(request):
    """Get / save / clear the draft for (user, conversation)."""
    from .scheduled_messaging import save_draft, get_draft, delete_draft

    conv_id = None
    if request.method == 'GET' or request.method == 'DELETE':
        conv_id = request.query_params.get('conversation_id') or (request.data or {}).get('conversation_id')
    else:
        conv_id = request.data.get('conversation_id')
    conversation = _get_conversation_or_404(conv_id, request.user)
    if conversation is None:
        return Response({'error': 'المحادثة غير موجودة أو لست مشاركاً فيها'},
                        status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        draft = get_draft(request.user, conversation)
        return Response({
            'success': True,
            'draft': {
                'content': draft.content,
                'updated_at': draft.updated_at.isoformat(),
            } if draft else None,
        })

    if request.method == 'DELETE':
        delete_draft(request.user, conversation)
        return Response({'success': True, 'status': 'cleared'})

    reply_to = None
    reply_to_id = request.data.get('reply_to_message_id')
    if reply_to_id:
        reply_to = ChatMessage.objects.filter(message_id=reply_to_id, conversation=conversation).first()

    draft = save_draft(request.user, conversation, request.data.get('content', ''), reply_to=reply_to)
    return Response({'success': True, 'draft': {'content': draft.content,
                                                 'updated_at': draft.updated_at.isoformat()}})
