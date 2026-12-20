"""
IRAQ GYM - Notification Utilities
Functions for sending real-time notifications via WebSockets
"""
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from django.contrib.auth import get_user_model
from .models import Notification
import json

User = get_user_model()
channel_layer = get_channel_layer()


def send_notification(user_id, title, message, notification_type='system'):
    """
    Send a real-time notification to a user via WebSocket
    
    Args:
        user_id: ID of the user to notify
        title: Notification title
        message: Notification message
        notification_type: Type of notification (subscription_expiring, payment_reminder, etc.)
    """
    # Save notification to database
    notification = Notification.objects.create(
        trainee_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type
    )
    
    # Send via WebSocket
    room_group_name = f'notifications_{user_id}'
    
    async_to_sync(channel_layer.group_send)(
        room_group_name,
        {
            'type': 'notification',
            'notification': {
                'id': notification.id,
                'title': notification.title,
                'message': notification.message,
                'notification_type': notification.notification_type,
                'is_read': notification.is_read,
                'created_at': notification.created_at.isoformat()
            }
        }
    )
    
    return notification


def send_attendance_update(data):
    """
    Send attendance update to all connected clients
    
    Args:
        data: Dictionary containing attendance data
    """
    async_to_sync(channel_layer.group_send)(
        'attendance_updates',
        {
            'type': 'attendance_update',
            'data': data
        }
    )


def send_chat_message(sender_id, recipient_id, message):
    """
    Send a chat message via WebSocket
    
    Args:
        sender_id: ID of the sender
        recipient_id: ID of the recipient
        message: Message content
    """
    recipient_group = f'chat_{recipient_id}'
    
    async_to_sync(channel_layer.group_send)(
        recipient_group,
        {
            'type': 'chat_message',
            'message': message,
            'sender_id': sender_id
        }
    )


def send_subscription_expiring_notification(user_id, days_remaining):
    """Send notification when subscription is about to expire"""
    title = 'اشتراك على وشك الانتهاء'
    message = f'اشتراكك سينتهي خلال {days_remaining} يوم. يرجى التجديد لتجنب توقف الخدمة.'
    send_notification(user_id, title, message, 'subscription_expiring')


def send_subscription_expired_notification(user_id):
    """Send notification when subscription has expired"""
    title = 'اشتراك منتهي'
    message = 'اشتراكك قد انتهى. يرجى التجديد للاستمرار في استخدام الخدمة.'
    send_notification(user_id, title, message, 'subscription_expired')


def send_payment_reminder_notification(user_id, amount, due_date):
    """Send payment reminder notification"""
    title = 'تذكير بالدفع'
    message = f'لديك دفعة مستحقة بقيمة {amount} د.ع بتاريخ {due_date}.'
    send_notification(user_id, title, message, 'payment_reminder')


def send_attendance_marked_notification(user_id, date, status):
    """Send notification when attendance is marked"""
    title = 'تم تسجيل الحضور'
    message = f'تم تسجيل حضورك بتاريخ {date} - الحالة: {status}'
    send_notification(user_id, title, message, 'attendance_marked')


def send_trainer_message_notification(user_id, trainer_name, message):
    """Send notification when trainer sends a message"""
    title = f'رسالة من المدرب {trainer_name}'
    send_notification(user_id, title, message, 'trainer_message')
