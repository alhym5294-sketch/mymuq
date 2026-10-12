"""
Chat System WebSocket Consumers
Real-time messaging using Django Channels
"""

import json
import uuid
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async, sync_to_async
from django.contrib.auth.models import User
from django.utils import timezone

logger = logging.getLogger(__name__)

from .models import (
    Conversation, ConversationParticipant, ChatMessage,
    MessageReadStatus, BlockedUser, ChatSettings, UserOnlineStatus
)
from .message_service import MessageService, MessageServiceError


class ChatConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for real-time chat"""

    MAX_MESSAGE_LENGTH = 5000
    
    async def connect(self):
        """Handle WebSocket connection"""
        self.user = self.scope["user"]

        if not self.user.is_authenticated:
            await self.close()
            return

        self.conversation_id = self.scope["url_route"]["kwargs"]["conversation_id"]
        self.room_group_name = f"chat_{self.conversation_id}"

        # Check if user is a participant in the conversation
        is_participant = await self.is_conversation_participant()
        if not is_participant:
            await self.close()
            return

        # Check if user is blocked
        is_blocked = await self.is_user_blocked()
        if is_blocked:
            await self.close()
            return

        # Set user as online
        await self.set_user_online()

        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()

        # Send user joined notification
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "user_joined",
                "user_id": self.user.id,
                "username": self.user.username,
                "timestamp": timezone.now().isoformat()
            }
        )
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        if hasattr(self, 'room_group_name'):
            # Set user as offline
            await self.set_user_offline()

            # Leave room group
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )

            # Send user left notification
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "user_left",
                    "user_id": self.user.id,
                    "username": self.user.username,
                    "timestamp": timezone.now().isoformat()
                }
            )
    
    async def receive(self, text_data):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(text_data)
            message_type = data.get("type")

            if message_type == "chat_message":
                await self.handle_chat_message(data)
            elif message_type == "typing":
                await self.handle_typing_indicator(data)
            elif message_type == "mark_read":
                await self.handle_mark_read(data)
            elif message_type == "edit_message":
                await self.handle_edit_message(data)
            elif message_type == "delete_message":
                await self.handle_delete_message(data)
            elif message_type == "add_reaction":
                await self.handle_add_reaction(data)
            elif message_type == "ping":
                await self.handle_ping()
        except json.JSONDecodeError:
            await self.send_error("Invalid JSON format", code="bad_json")
        except Exception:
            logger.exception("Unhandled error while processing a WebSocket frame")
            await self.send_error("تعذّر تنفيذ الطلب", code="server_error")
    
    async def handle_chat_message(self, data):
        """Handle sending a chat message"""
        content = (data.get("content") or "").strip()
        reply_to_id = data.get("reply_to")
        client_id = data.get("client_id")
        client_message_id = data.get("client_message_id")

        if not content:
            await self.send_error("Message content is required", code="empty_content")
            return
        if len(content) > self.MAX_MESSAGE_LENGTH:
            await self.send_error(
                f"الرسالة تتجاوز {self.MAX_MESSAGE_LENGTH} حرفًا", code="too_long"
            )
            return

        # Create message. MessageService broadcasts the chat_message event to the
        # room group, so broadcasting it again here would deliver it twice.
        message = await self.create_message(content, reply_to_id, client_message_id)

        if message is None:
            # Nothing was stored: tell the client so it can keep the draft visible
            # instead of showing a message that never reached the database.
            await self.send_error("تعذّر حفظ الرسالة", code="not_saved", client_id=client_id)
            return

        # Mark as delivered for other participants
        await self.mark_message_as_delivered_for_others(message)

        # Direct ack to the sender (with client_id echo) for optimistic-UI reconciliation
        message_data = await self.serialize_message(message)
        if client_id:
            message_data["client_id"] = client_id
        await self.send(text_data=json.dumps({
            "type": "message_ack",
            "message": message_data,
            "sender_id": self.user.id,
            "timestamp": timezone.now().isoformat(),
        }))

    async def handle_typing_indicator(self, data):
        """Handle typing indicator"""
        is_typing = data.get("is_typing", False)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "typing_indicator",
                "user_id": self.user.id,
                "username": self.user.username,
                "is_typing": is_typing,
                "timestamp": timezone.now().isoformat()
            }
        )
    
    async def handle_mark_read(self, data):
        """Handle marking messages as read"""
        message_id = data.get("message_id")
        
        if message_id:
            await self.mark_message_as_read(message_id)
            
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "message_read",
                    "message_id": message_id,
                    "user_id": self.user.id,
                    "timestamp": timezone.now().isoformat()
                }
            )
    
    async def handle_edit_message(self, data):
        """Handle editing a message"""
        message_id = data.get("message_id")
        new_content = data.get("content")
        
        if not message_id or not new_content:
            await self.send_error("message_id and content are required")
            return
        
        message = await self.edit_message(message_id, new_content)
        if message:
            message_data = await self.serialize_message(message)
            
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "message_edited",
                    "message": message_data,
                    "timestamp": timezone.now().isoformat()
                }
            )
    
    async def handle_delete_message(self, data):
        """Handle deleting a message"""
        message_id = data.get("message_id")

        if not message_id:
            await self.send_error("message_id is required")
            return

        success = await self.delete_message(message_id)
        if success:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "message_deleted",
                    "message_id": message_id,
                    "deleted_by": self.user.id,
                    "timestamp": timezone.now().isoformat()
                }
            )

    async def handle_add_reaction(self, data):
        """Handle adding a reaction to a message"""
        message_id = data.get("message_id")
        reaction_type = data.get("reaction_type")

        if not message_id or not reaction_type:
            await self.send_error("message_id and reaction_type are required")
            return

        try:
            from .models import ChatMessage, ChatMessageReaction

            # Get the message (scoped to this conversation)
            message = await sync_to_async(ChatMessage.objects.get)(
                message_id=message_id,
                conversation__conversation_id=self.conversation_id,
            )

            # Validate reaction type
            valid_reactions = [choice[0] for choice in ChatMessageReaction.REACTION_CHOICES]
            if reaction_type not in valid_reactions:
                await self.send_error("Invalid reaction type")
                return

            # Check if user already reacted with this type
            existing_reaction = await sync_to_async(
                ChatMessageReaction.objects.filter(
                    message=message,
                    user=self.user,
                    reaction_type=reaction_type
                ).first
            )()

            if existing_reaction:
                # Remove reaction if already exists (toggle)
                await sync_to_async(existing_reaction.delete)()
                reaction_action = "removed"
            else:
                # Add new reaction
                await sync_to_async(ChatMessageReaction.objects.create)(
                    message=message,
                    user=self.user,
                    reaction_type=reaction_type
                )
                reaction_action = "added"

            # Get all reactions for this message
            reactions = await sync_to_async(
                lambda: list(ChatMessageReaction.objects.filter(message=message).select_related('user'))
            )()

            # Format reactions for broadcast
            reactions_data = [
                {
                    "reaction_type": r.reaction_type,
                    "emoji": r.get_emoji(),
                    "user_id": r.user.id,
                    "username": r.user.username
                }
                for r in reactions
            ]

            # Broadcast the reaction update
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "reaction",
                    "message_id": message_id,
                    "reaction_type": reaction_type,
                    "action": reaction_action,
                    "user_id": self.user.id,
                    "username": self.user.username,
                    "reactions": reactions_data,
                    "timestamp": timezone.now().isoformat()
                }
            )

        except ChatMessage.DoesNotExist:
            await self.send_error("Message not found")
        except Exception as e:
            logger.error(f"Error handling reaction: {e}")
            await self.send_error("Failed to handle reaction")

    async def handle_ping(self):
        """Handle ping/heartbeat"""
        # Update user activity
        await self.update_user_activity()
        # Send pong response
        await self.send(text_data=json.dumps({"type": "pong"}))
    
    async def chat_message(self, event):
        """Send chat message to WebSocket"""
        await self.send(text_data=json.dumps({
            "type": "chat_message",
            "message": event["message"],
            "sender_id": event["sender_id"],
            "timestamp": event["timestamp"]
        }))
    
    async def typing_indicator(self, event):
        """Send typing indicator to WebSocket"""
        await self.send(text_data=json.dumps({
            "type": "typing_indicator",
            "user_id": event["user_id"],
            "username": event["username"],
            "is_typing": event["is_typing"],
            "timestamp": event["timestamp"]
        }))
    
    async def message_read(self, event):
        """Send message read notification to WebSocket"""
        await self.send(text_data=json.dumps({
            "type": "message_read",
            "message_id": event["message_id"],
            "user_id": event["user_id"],
            "timestamp": event["timestamp"]
        }))
    
    async def message_edited(self, event):
        """Send message edited notification to WebSocket"""
        await self.send(text_data=json.dumps({
            "type": "message_edited",
            "message": event["message"],
            "timestamp": event["timestamp"]
        }))
    
    async def message_deleted(self, event):
        """Send message deleted notification to WebSocket"""
        await self.send(text_data=json.dumps({
            "type": "message_deleted",
            "message_id": event["message_id"],
            "deleted_by": event["deleted_by"],
            "timestamp": event["timestamp"]
        }))
    
    async def user_joined(self, event):
        """Send user joined notification to WebSocket"""
        await self.send(text_data=json.dumps({
            "type": "user_joined",
            "user_id": event["user_id"],
            "username": event["username"],
            "timestamp": event["timestamp"]
        }))
    
    async def user_left(self, event):
        """Send user left notification to WebSocket"""
        await self.send(text_data=json.dumps({
            "type": "user_left",
            "user_id": event["user_id"],
            "username": event["username"],
            "timestamp": event["timestamp"]
        }))

    async def message_delivered(self, event):
        """Send message delivered notification to WebSocket"""
        await self.send(text_data=json.dumps({
            "type": "message_delivered",
            "message_id": event["message_id"],
            "sender_id": event["sender_id"],
            "timestamp": event["timestamp"]
        }))

    async def reaction(self, event):
        """Send reaction notification to WebSocket"""
        await self.send(text_data=json.dumps({
            "type": "reaction",
            "message_id": event["message_id"],
            "reaction_type": event["reaction_type"],
            "action": event["action"],
            "user_id": event["user_id"],
            "username": event["username"],
            "reactions": event["reactions"],
            "timestamp": event["timestamp"]
        }))
    
    async def send_error(self, message, code="error", client_id=None):
        """Send an error to the client. `message` is user-safe; details stay in the log."""
        payload = {
            "type": "error",
            "code": code,
            "message": message,
        }
        if client_id:
            payload["client_id"] = client_id
        await self.send(text_data=json.dumps(payload))
    
    # Database operations (sync to async)
    
    @database_sync_to_async
    def is_conversation_participant(self):
        """Check if user is a participant in the conversation"""
        try:
            conversation = Conversation.objects.get(conversation_id=self.conversation_id)
            return conversation.participants.filter(id=self.user.id).exists()
        except Conversation.DoesNotExist:
            return False
    
    @database_sync_to_async
    def is_user_blocked(self):
        """Check if user is blocked by any participant"""
        try:
            conversation = Conversation.objects.get(conversation_id=self.conversation_id)
            participants = conversation.participants.all()
            return BlockedUser.objects.filter(
                blocker__in=participants,
                blocked=self.user
            ).exists()
        except Conversation.DoesNotExist:
            return False
    
    @database_sync_to_async
    def create_message(self, content, reply_to_id=None, client_message_id=None):
        """Create a new message using MessageService"""
        try:
            conversation = Conversation.objects.get(conversation_id=self.conversation_id)

            # Handle reply_to (must belong to this conversation)
            reply_to = None
            if reply_to_id:
                try:
                    reply_to = ChatMessage.objects.get(
                        message_id=reply_to_id,
                        conversation__conversation_id=self.conversation_id,
                    )
                except ChatMessage.DoesNotExist:
                    pass

            # Use MessageService
            message = MessageService.send_message(
                sender=self.user,
                conversation=conversation,
                message_type=MessageService.TYPE_TEXT,
                content=content,
                reply_to=reply_to,
                client_message_id=client_message_id
            )

            return message
        except Conversation.DoesNotExist:
            logger.warning("Chat message dropped: conversation %s missing", self.conversation_id)
            return None
        except MessageServiceError as exc:
            logger.warning("Chat message rejected by service: %s", exc)
            return None
        except Exception:
            logger.exception("Chat message could not be stored")
            return None
    
    @database_sync_to_async
    def mark_message_as_read(self, message_id):
        """Mark a message as read using MessageService"""
        try:
            message = ChatMessage.objects.get(
                message_id=message_id,
                conversation__conversation_id=self.conversation_id,
            )
            MessageService.mark_as_read(self.user, message)
        except ChatMessage.DoesNotExist:
            pass
        except MessageServiceError:
            pass

    @database_sync_to_async
    def edit_message(self, message_id, new_content):
        """Edit a message using MessageService"""
        try:
            message = ChatMessage.objects.get(
                message_id=message_id,
                conversation__conversation_id=self.conversation_id,
            )
            return MessageService.edit_message(self.user, message, new_content)
        except ChatMessage.DoesNotExist:
            return None
        except MessageServiceError:
            return None

    @database_sync_to_async
    def delete_message(self, message_id):
        """Delete a message (soft delete) using MessageService"""
        try:
            message = ChatMessage.objects.get(
                message_id=message_id,
                conversation__conversation_id=self.conversation_id,
            )
            return MessageService.delete_message(self.user, message)
        except ChatMessage.DoesNotExist:
            return False
        except MessageServiceError:
            return False
    
    @database_sync_to_async
    def update_conversation_timestamp(self):
        """Update conversation's last_message_at"""
        try:
            conversation = Conversation.objects.get(conversation_id=self.conversation_id)
            conversation.last_message_at = timezone.now()
            conversation.save()
        except Conversation.DoesNotExist:
            pass

    async def mark_message_as_delivered_for_others(self, message):
        """Mark message as delivered for other participants"""
        try:
            # Mark as delivered in the message
            await database_sync_to_async(message.mark_as_delivered)()

            # Send delivery notification to sender
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "message_delivered",
                    "message_id": str(message.message_id),
                    "sender_id": self.user.id,
                    "timestamp": timezone.now().isoformat()
                }
            )
        except Exception as e:
            logger.error(f"Error marking message as delivered: {e}")

    @database_sync_to_async
    def set_user_online(self):
        """Set user as online"""
        try:
            status = UserOnlineStatus.get_user_status(self.user)
            status.set_online()
        except Exception as e:
            logger.error(f"Error setting user online: {e}")

    @database_sync_to_async
    def set_user_offline(self):
        """Set user as offline"""
        try:
            status = UserOnlineStatus.get_user_status(self.user)
            status.set_offline()
        except Exception as e:
            logger.error(f"Error setting user offline: {e}")

    @database_sync_to_async
    def update_user_activity(self):
        """Update user last activity"""
        try:
            status = UserOnlineStatus.get_user_status(self.user)
            status.update_activity()
        except Exception as e:
            logger.error(f"Error updating user activity: {e}")
    
    @database_sync_to_async
    def serialize_message(self, message):
        """Serialize message for WebSocket transmission"""
        from .message_service import serialize_chat_message
        return serialize_chat_message(message, for_user=self.user)


class NotificationConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for real-time notifications"""
    
    async def connect(self):
        """Handle WebSocket connection"""
        self.user = self.scope["user"]
        
        if not self.user.is_authenticated:
            await self.close()
            return
        
        self.user_group_name = f"notifications_{self.user.id}"
        
        # Join user's notification group
        await self.channel_layer.group_add(
            self.user_group_name,
            self.channel_name
        )
        
        await self.accept()
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection"""
        if hasattr(self, 'user_group_name'):
            await self.channel_layer.group_discard(
                self.user_group_name,
                self.channel_name
            )
    
    async def notification(self, event):
        """Send notification to WebSocket"""
        await self.send(text_data=json.dumps({
            "type": "notification",
            "notification": event["notification"],
            "timestamp": event["timestamp"]
        }))
    
    async def typing(self, event):
        """Send typing indicator to WebSocket"""
        await self.send(text_data=json.dumps({
            "type": "typing",
            "user_id": event["user_id"],
            "is_typing": event["is_typing"],
            "timestamp": event["timestamp"]
        }))
