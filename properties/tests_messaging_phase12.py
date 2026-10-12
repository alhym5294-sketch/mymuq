"""
Phase 1 + 2 messaging tests: idempotent send, notification dispatch,
privacy, dedup, and realtime no-op safety.

Run: python manage.py test properties.tests_messaging_phase12
"""
import uuid

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings

from .models import Conversation, ChatMessage, NotificationRecipient
from .message_service import MessageService
from . import messaging_notifications
from . import realtime


class MessagingPhase12Tests(TestCase):
    def setUp(self):
        cache.clear()
        self.alice = User.objects.create_user('alice', password='x')
        self.bob = User.objects.create_user('bob', password='x')
        self.mallory = User.objects.create_user('mallory', password='x')
        self.conv = Conversation.objects.create(
            conversation_type='private', name='test')
        self.conv.participants.set([self.alice, self.bob])

    # ---------------- Phase 2: idempotency ----------------

    def test_duplicate_client_message_id_returns_original(self):
        cid = str(uuid.uuid4())
        m1 = MessageService.send_message(
            sender=self.alice, conversation=self.conv,
            message_type='text', content='hello', client_message_id=cid)
        m2 = MessageService.send_message(
            sender=self.alice, conversation=self.conv,
            message_type='text', content='hello', client_message_id=cid)
        self.assertEqual(m1.message_id, m2.message_id)
        self.assertEqual(
            ChatMessage.objects.filter(client_message_id=cid).count(), 1)

    def test_distinct_client_message_ids_create_distinct_messages(self):
        m1 = MessageService.send_message(
            sender=self.alice, conversation=self.conv,
            message_type='text', content='a', client_message_id=str(uuid.uuid4()))
        m2 = MessageService.send_message(
            sender=self.alice, conversation=self.conv,
            message_type='text', content='b', client_message_id=str(uuid.uuid4()))
        self.assertNotEqual(m1.message_id, m2.message_id)

    def test_no_client_message_id_creates_independent_messages(self):
        m1 = MessageService.send_message(
            sender=self.alice, conversation=self.conv,
            message_type='text', content='x')
        m2 = MessageService.send_message(
            sender=self.alice, conversation=self.conv,
            message_type='text', content='x')
        self.assertNotEqual(m1.message_id, m2.message_id)

    def test_same_client_id_different_sender_are_independent(self):
        cid = str(uuid.uuid4())
        m1 = MessageService.send_message(
            sender=self.alice, conversation=self.conv,
            message_type='text', content='hi', client_message_id=cid)
        m2 = MessageService.send_message(
            sender=self.bob, conversation=self.conv,
            message_type='text', content='hi', client_message_id=cid)
        self.assertNotEqual(m1.message_id, m2.message_id)

    # ---------------- Phase 1b: notification dispatch ----------------

    def test_new_message_notifies_other_participant_not_sender(self):
        msg = MessageService.send_message(
            sender=self.alice, conversation=self.conv,
            message_type='text', content='secret body text')
        cache.clear()  # avoid cross-test dedupe collision on cache-only state
        messaging_notifications.dispatch_new_message(msg)

        recipients = NotificationRecipient.objects.filter(
            notification__metadata__conversation_id=str(self.conv.conversation_id))
        recipient_users = [r.user_id for r in recipients]
        self.assertIn(self.bob.id, recipient_users)
        self.assertNotIn(self.alice.id, recipient_users)

    def test_notification_body_never_contains_message_content(self):
        secret = 'ZZZ-PRIVATE-CONTENT-9137'
        msg = MessageService.send_message(
            sender=self.alice, conversation=self.conv,
            message_type='text', content=secret)
        cache.clear()
        messaging_notifications.dispatch_new_message(msg)
        for r in NotificationRecipient.objects.filter(notification__metadata__message_id=str(msg.message_id)):
            body = r.notification.description or getattr(r.notification, 'message', '')
            self.assertNotIn(secret, body)
            self.assertNotIn(secret, r.notification.title)

    def test_duplicate_dispatch_is_deduplicated(self):
        msg = MessageService.send_message(
            sender=self.alice, conversation=self.conv,
            message_type='text', content='dup')
        cache.clear()
        messaging_notifications.dispatch_new_message(msg)
        first = NotificationRecipient.objects.filter(
            notification__metadata__message_id=str(msg.message_id),
            user=self.bob).count()
        messaging_notifications.dispatch_new_message(msg)
        second = NotificationRecipient.objects.filter(
            notification__metadata__message_id=str(msg.message_id),
            user=self.bob).count()
        self.assertEqual(first, second)

    def test_blocked_sender_receives_no_special_path(self):
        # Non-participant must not be able to send into this conversation.
        with self.assertRaises(Exception):
            MessageService.send_message(
                sender=self.mallory, conversation=self.conv,
                message_type='text', content='intrude')

    # ---------------- Phase 1: realtime safety ----------------

    @override_settings(USE_WEBSOCKETS=False)
    def test_broadcast_is_safe_noop_when_websockets_disabled(self):
        msg = MessageService.send_message(
            sender=self.alice, conversation=self.conv,
            message_type='text', content='nb')
        # Must return False and never raise when WebSockets are off.
        self.assertFalse(realtime.broadcast_message_created(msg))

    # ---------------- Phase 1b: property change via real signal ----------------

    def test_property_price_change_notifies_chat_viewers(self):
        from .models import Property
        prop = Property.objects.create(
            title='عقار اختباري', type='apartment', district='d1',
            location='loc', price=100000, phone='0500000',
            slug=f'test-prop-{uuid.uuid4().hex[:8]}', status='published')
        MessageService.send_message(
            sender=self.alice, conversation=self.conv,
            message_type='text', content='شاهد هذا', property_obj=prop)
        cache.clear()
        prop.refresh_from_db()
        prop.price = 150000
        prop.save()
        self.assertTrue(
            NotificationRecipient.objects.filter(
                notification__notification_type='property',
                user=self.bob).exists())
