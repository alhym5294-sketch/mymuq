"""مستهلكو WebSocket للإشعارات الفورية."""
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.utils import timezone
from schoolx.comms.models import Notification

User = get_user_model()


class NotificationConsumer(AsyncWebsocketConsumer):
    """مستهلك إشعارات فورية — يتصل كل مستخدم بقناته الخاصة."""

    async def connect(self):
        """الاتصال بقناة الإشعارات الخاصة بالمستخدم."""
        self.user = self.scope["user"]
        if self.user.is_anonymous:
            await self.close()
            return

        self.notification_group_name = f"notifications_{self.user.id}"
        await self.channel_layer.group_add(self.notification_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        """فصل الاتصال."""
        if hasattr(self, 'notification_group_name'):
            await self.channel_layer.group_discard(
                self.notification_group_name,
                self.channel_name
            )

    async def receive(self, text_data):
        """استقبال الرسائل من العميل."""
        try:
            data = json.loads(text_data)
            action = data.get('action')

            if action == 'mark_read':
                notification_id = data.get('notification_id')
                await self.mark_notification_read(notification_id)
            elif action == 'mark_all_read':
                await self.mark_all_notifications_read()
        except json.JSONDecodeError:
            pass

    async def notification_message(self, event):
        """إرسال إشعار جديد للعميل."""
        await self.send(text_data=json.dumps({
            'type': 'notification',
            'data': event['data']
        }))

    @database_sync_to_async
    def mark_notification_read(self, notification_id):
        """تعليم إشعار كمقروء."""
        try:
            notification = Notification.objects.get(
                id=notification_id,
                recipient=self.user
            )
            notification.read_at = timezone.now()
            notification.save(update_fields=['read_at'])
        except Notification.DoesNotExist:
            pass

    @database_sync_to_async
    def mark_all_notifications_read(self):
        """تعليم كل الإشعارات كمقروءة."""
        Notification.objects.filter(
            recipient=self.user,
            read_at__isnull=True
        ).update(read_at=timezone.now())
