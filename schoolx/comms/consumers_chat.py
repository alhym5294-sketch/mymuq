"""مستهلكو WebSocket للدردشة المباشرة."""
import json
import asyncio
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.utils import timezone
from asgiref.sync import sync_to_async

from schoolx.comms.models_chat import ChatRoom, ChatMessage, TypingIndicator

User = get_user_model()


class ChatConsumer(AsyncWebsocketConsumer):
    """مستهلك دردشة فورية — غرفة دردشة واحدة لكل اتصال."""

    async def connect(self):
        """الاتصال بقناة الدردشة."""
        self.user = self.scope["user"]
        if self.user.is_anonymous:
            await self.close()
            return

        self.room_id = self.scope["url_route"]["kwargs"]["room_id"]
        self.room_group_name = f"chat_{self.room_id}"

        # التحقق من أن المستخدم مشارك في الغرفة
        is_participant = await self.check_participant()
        if not is_participant:
            await self.close()
            return

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        """فصل الاتصال."""
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
            # إزالة مؤشر الكتابة
            await self.remove_typing_indicator()

    async def receive(self, text_data):
        """استقبال الرسائل من العميل."""
        try:
            data = json.loads(text_data)
            action = data.get('action')

            if action == 'send_message':
                await self.send_message(data)
            elif action == 'typing_start':
                await self.start_typing()
            elif action == 'typing_stop':
                await self.stop_typing()
            elif action == 'mark_read':
                await self.mark_message_read(data.get('message_id'))
        except json.JSONDecodeError:
            pass

    async def chat_message(self, event):
        """إرسال رسالة دردشة للعميل."""
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            'data': event['data']
        }))

    async def typing_indicator(self, event):
        """إرسال مؤشر الكتابة للعميل."""
        await self.send(text_data=json.dumps({
            'type': 'typing_indicator',
            'data': event['data']
        }))

    async def user_joined(self, event):
        """إشعار بانضمام مستخدم."""
        await self.send(text_data=json.dumps({
            'type': 'user_joined',
            'data': event['data']
        }))

    async def user_left(self, event):
        """إشعار بمغادرة مستخدم."""
        await self.send(text_data=json.dumps({
            'type': 'user_left',
            'data': event['data']
        }))

    @database_sync_to_async
    def check_participant(self):
        """التحقق من أن المستخدم مشارك في الغرفة."""
        from schoolx.comms.models_chat import ChatParticipant
        return ChatParticipant.objects.filter(
            room_id=self.room_id,
            user=self.user
        ).exists()

    @database_sync_to_async
    def send_message(self, data):
        """إرسال رسالة دردشة."""
        from schoolx.comms.models_chat import ChatRoom, ChatMessage

        try:
            room = ChatRoom.objects.get(id=self.room_id)
            message = ChatMessage.objects.create(
                room=room,
                sender=self.user,
                message_type=data.get('message_type', 'text'),
                content=data.get('content', ''),
                reply_to_id=data.get('reply_to_id')
            )

            # إرسال للمشاركين
            async_to_sync(self.channel_layer.group_send)(
                self.room_group_name,
                {
                    'type': 'chat_message',
                    'data': {
                        'id': message.id,
                        'sender': self.user.full_name,
                        'sender_id': self.user.id,
                        'content': message.content,
                        'message_type': message.message_type,
                        'created_at': message.created_at.isoformat(),
                    }
                }
            )
        except ChatRoom.DoesNotExist:
            pass

    @database_sync_to_async
    def start_typing(self):
        """بدء الكتابة."""
        from schoolx.comms.models_chat import ChatRoom, TypingIndicator

        try:
            room = ChatRoom.objects.get(id=self.room_id)
            indicator, created = TypingIndicator.objects.get_or_create(
                room=room,
                user=self.user
            )

            # إرسال إشعار للمشاركين
            async_to_sync(self.channel_layer.group_send)(
                self.room_group_name,
                {
                    'type': 'typing_indicator',
                    'data': {
                        'user': self.user.full_name,
                        'user_id': self.user.id,
                        'is_typing': True
                    }
                }
            )
        except ChatRoom.DoesNotExist:
            pass

    @database_sync_to_async
    def stop_typing(self):
        """إيقاف الكتابة."""
        from schoolx.comms.models_chat import TypingIndicator

        TypingIndicator.objects.filter(
            room_id=self.room_id,
            user=self.user
        ).delete()

        # إرسال إشعار للمشاركين
        async_to_sync(self.channel_layer.group_send)(
            self.room_group_name,
            {
                'type': 'typing_indicator',
                'data': {
                    'user': self.user.full_name,
                    'user_id': self.user.id,
                    'is_typing': False
                }
            }
        )

    @database_sync_to_async
    def remove_typing_indicator(self):
        """إزالة مؤشر الكتابة عند الفصل."""
        from schoolx.comms.models_chat import TypingIndicator

        TypingIndicator.objects.filter(
            room_id=self.room_id,
            user=self.user
        ).delete()

    @database_sync_to_async
    def mark_message_read(self, message_id):
        """تعليم الرسالة كمقروءة."""
        from schoolx.comms.models_chat import ChatMessage, MessageRead

        try:
            message = ChatMessage.objects.get(id=message_id)
            MessageRead.objects.get_or_create(
                message=message,
                user=self.user
            )
        except ChatMessage.DoesNotExist:
            pass
