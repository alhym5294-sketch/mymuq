"""
Test suite for advanced messaging: scheduled messages, drafts, undo-send,
reply reminders, pin expiry, poll sync and permission checks.
"""

from datetime import timedelta
from uuid import uuid4

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.utils import timezone

from .models import (
    ChatMessage, Conversation, ConversationParticipant,
    ScheduledMessage, MessageDraft, NotificationRecipient,
)
from .message_service import MessageService
from . import scheduled_messaging as sm


class MessagingMixin:
    def make_user(self, username):
        return User.objects.create_user(
            username=username, email=f'{username}@example.com', password='testpass123')

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        super().setUp()

    def make_conversation(self, *users):
        conv = Conversation.objects.create(
            conversation_type=Conversation.TYPE_DIRECT,
            created_by=users[0], is_active=True)
        for i, u in enumerate(users):
            ConversationParticipant.objects.create(
                conversation=conv, user=u, role='admin' if i == 0 else 'member')
        return conv


class ScheduleMessagingTest(MessagingMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.user1 = self.make_user('sched_u1')
        self.user2 = self.make_user('sched_u2')
        self.outsider = self.make_user('sched_out')
        self.conversation = self.make_conversation(self.user1, self.user2)

    def test_schedule_creates_pending_row(self):
        item = sm.schedule_message(
            self.user1, self.conversation, 'مرحبا مجدول',
            timezone.now() + timedelta(minutes=5))
        self.assertEqual(item.status, ScheduledMessage.STATUS_PENDING)
        self.assertEqual(item.content, 'مرحبا مجدول')

    def test_schedule_rejects_past_time(self):
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            sm.schedule_message(self.user1, self.conversation, 'x',
                                timezone.now() - timedelta(minutes=1))

    def test_schedule_rejects_non_participant(self):
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            sm.schedule_message(self.outsider, self.conversation, 'x',
                                timezone.now() + timedelta(minutes=5))

    def test_idempotency_key_returns_existing(self):
        key = uuid4()
        a = sm.schedule_message(self.user1, self.conversation, 'محتوى',
                                timezone.now() + timedelta(minutes=5), idempotency_key=key)
        b = sm.schedule_message(self.user1, self.conversation, 'محتوى',
                                timezone.now() + timedelta(minutes=5), idempotency_key=key)
        self.assertEqual(a.pk, b.pk)
        self.assertEqual(ScheduledMessage.objects.filter(idempotency_key=key).count(), 1)

    def test_process_due_sends_once(self):
        item = ScheduledMessage.objects.create(
            conversation=self.conversation, sender=self.user1,
            content='الآن', scheduled_at=timezone.now() - timedelta(seconds=1))
        sent = sm.process_due_scheduled()
        self.assertEqual(sent, 1)
        item.refresh_from_db()
        self.assertEqual(item.status, ScheduledMessage.STATUS_SENT)
        self.assertIsNotNone(item.created_message)
        # Running again sends nothing new
        self.assertEqual(sm.process_due_scheduled(), 0)
        self.assertEqual(
            ChatMessage.objects.filter(conversation=self.conversation, content='الآن').count(), 1)

    def test_retry_after_failure_never_double_sends(self):
        item = ScheduledMessage.objects.create(
            conversation=self.conversation, sender=self.user1,
            content='retry', scheduled_at=timezone.now() - timedelta(seconds=1))
        # process_due_scheduled swallows send failures and requeues the row
        with self._patch_send_failure():
            sm.process_due_scheduled()
        item.refresh_from_db()
        # Claimed then failed -> back to pending with attempts=1
        self.assertEqual(item.status, ScheduledMessage.STATUS_PENDING)
        self.assertEqual(item.attempts, 1)
        # Second normal run sends exactly once
        sm.process_due_scheduled()
        item.refresh_from_db()
        self.assertEqual(item.status, ScheduledMessage.STATUS_SENT)
        self.assertEqual(
            ChatMessage.objects.filter(conversation=self.conversation, content='retry').count(), 1)

    class _Boom(Exception):
        pass

    def _patch_send_failure(self):
        from unittest import mock
        return mock.patch.object(
            MessageService, 'send_message',
            side_effect=ScheduleMessagingTest._Boom('boom'))

    def test_pending_cannot_cancel_after_processing_started(self):
        item = ScheduledMessage.objects.create(
            conversation=self.conversation, sender=self.user1,
            content='cancels', scheduled_at=timezone.now() - timedelta(seconds=1),
            status=ScheduledMessage.STATUS_SENT)
        self.assertFalse(item.cancel())

    def test_cancel_pending(self):
        item = ScheduledMessage.objects.create(
            conversation=self.conversation, sender=self.user1,
            content='cancels', scheduled_at=timezone.now() + timedelta(minutes=5))
        self.assertTrue(item.cancel())
        item.refresh_from_db()
        self.assertEqual(item.status, ScheduledMessage.STATUS_CANCELLED)


class UndoSendTest(MessagingMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.user1 = self.make_user('undo_u1')
        self.user2 = self.make_user('undo_u2')
        self.conversation = self.make_conversation(self.user1, self.user2)
        self.msg = MessageService.send_message(
            sender=self.user1, conversation=self.conversation,
            message_type='text', content='وقود للاختبار')

    def test_undo_within_window(self):
        self.assertTrue(sm.undo_send(self.user1, self.msg))
        self.msg.refresh_from_db()
        self.assertTrue(self.msg.is_recalled)
        self.assertEqual(self.msg.content, '')

    @override_settings(MESSAGE_UNDO_WINDOW_SECONDS=60)
    def test_undo_after_window_fails(self):
        ChatMessage.objects.filter(pk=self.msg.pk).update(
            created_at=timezone.now() - timedelta(seconds=61))
        self.assertFalse(sm.undo_send(self.user1, self.msg))

    def test_undo_only_sender(self):
        self.assertFalse(sm.undo_send(self.user2, self.msg))


class PinExpiryTest(MessagingMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.user1 = self.make_user('pin_u1')
        self.user2 = self.make_user('pin_u2')
        self.outsider = self.make_user('pin_out')
        self.conversation = self.make_conversation(self.user1, self.user2)
        self.msg = MessageService.send_message(
            sender=self.user1, conversation=self.conversation,
            message_type='text', content='pin me')

    def test_pin_with_future_expiry_effective(self):
        ok = sm.pin_message(self.user1, self.msg,
                            until=timezone.now() + timedelta(hours=1))
        self.assertTrue(ok)
        self.assertTrue(sm.is_effectively_pinned(self.msg))

    def test_pin_with_past_expiry_not_effective(self):
        sm.pin_message(self.user1, self.msg, until=timezone.now() - timedelta(seconds=5))
        msg = ChatMessage.objects.get(pk=self.msg.pk)
        self.assertTrue(msg.is_pinned)
        self.assertFalse(sm.is_effectively_pinned(msg))

    def test_non_participant_cannot_pin(self):
        self.assertFalse(sm.pin_message(self.outsider, self.msg))

    def test_unpin(self):
        sm.pin_message(self.user1, self.msg)
        sm.unpin_message(ChatMessage.objects.get(pk=self.msg.pk))
        msg = ChatMessage.objects.get(pk=self.msg.pk)
        self.assertFalse(msg.is_pinned)
        self.assertIsNone(msg.pinned_until)


class DraftTest(MessagingMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.user1 = self.make_user('draft_u1')
        self.user2 = self.make_user('draft_u2')
        self.conversation = self.make_conversation(self.user1, self.user2)

    def test_save_get_delete(self):
        sm.save_draft(self.user1, self.conversation, 'نصف جملة')
        draft = sm.get_draft(self.user1, self.conversation)
        self.assertEqual(draft.content, 'نصف جملة')
        sm.save_draft(self.user1, self.conversation, 'نصف جملة كامل')
        self.assertEqual(MessageDraft.objects.filter(user=self.user1).count(), 1)
        self.assertEqual(sm.get_draft(self.user1, self.conversation).content, 'نصف جملة كامل')
        sm.delete_draft(self.user1, self.conversation)
        self.assertIsNone(sm.get_draft(self.user1, self.conversation))

    def test_draft_cleared_on_send(self):
        sm.save_draft(self.user1, self.conversation, 'مسودة ستختفي')
        MessageService.send_message(
            sender=self.user1, conversation=self.conversation,
            message_type='text', content='تم الإرسال')
        self.assertIsNone(sm.get_draft(self.user1, self.conversation))


class ReplyReminderTest(MessagingMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.user1 = self.make_user('rem_u1')
        self.user2 = self.make_user('rem_u2')
        self.conversation = self.make_conversation(self.user1, self.user2)

    def test_reminder_only_to_non_repliers(self):
        # user1 sends a message asking user2 to reply
        msg = MessageService.send_message(
            sender=self.user1, conversation=self.conversation,
            message_type='text', content='رد من فضلك')
        msg.remind_at = timezone.now() - timedelta(seconds=1)
        msg.reminder_sent = False
        msg.save(update_fields=['remind_at', 'reminder_sent'])

        # user2 replied after the message -> should NOT be reminded
        MessageService.send_message(
            sender=self.user2, conversation=self.conversation,
            message_type='text', content='تم')

        notified = sm.process_due_reminders()
        self.assertEqual(notified, 0)

    def test_reminder_fires_for_silent_participant(self):
        msg = MessageService.send_message(
            sender=self.user1, conversation=self.conversation,
            message_type='text', content='هل رأيت هذا؟')
        ChatMessage.objects.filter(pk=msg.pk).update(
            remind_at=timezone.now() - timedelta(seconds=1), reminder_sent=False)

        sm.process_due_reminders()

        msg.refresh_from_db()
        self.assertTrue(msg.reminder_sent)
        self.assertTrue(
            NotificationRecipient.objects.filter(
                user=self.user2,
                notification__metadata__event='reply_reminder',
            ).exists())

    def test_reminder_does_not_notify_sender(self):
        msg = MessageService.send_message(
            sender=self.user1, conversation=self.conversation,
            message_type='text', content='رسالة لأجل التذكير')
        ChatMessage.objects.filter(pk=msg.pk).update(
            remind_at=timezone.now() - timedelta(seconds=1), reminder_sent=False)

        sm.process_due_reminders()

        self.assertFalse(
            NotificationRecipient.objects.filter(
                user=self.user1,
                notification__metadata__event='reply_reminder',
            ).exists())


class MessengerApiTest(MessagingMixin, TestCase):
    """HTTP-level checks for the AJAX poll/send endpoints."""

    def setUp(self):
        super().setUp()
        self.user1 = self.make_user('api_u1')
        self.user2 = self.make_user('api_u2')
        self.outsider = self.make_user('api_out')
        self.conversation = self.make_conversation(self.user1, self.user2)
        self.client.force_login(self.user1)

    def test_poll_requires_membership(self):
        self.client.force_login(self.outsider)
        resp = self.client.get('/api/messenger/poll/',
                               {'conversation_id': str(self.conversation.conversation_id)})
        self.assertEqual(resp.status_code, 404)

    def test_poll_incremental_sync_uses_chronological_anchor(self):
        m1 = MessageService.send_message(sender=self.user2, conversation=self.conversation,
                                         message_type='text', content='أول')
        m2 = MessageService.send_message(sender=self.user2, conversation=self.conversation,
                                         message_type='text', content='ثاني')
        # Ensure distinct created_at ordering regardless of clock resolution
        ChatMessage.objects.filter(pk=m2.pk).update(created_at=m1.created_at + timedelta(seconds=1))

        resp = self.client.get('/api/messenger/poll/', {
            'conversation_id': str(self.conversation.conversation_id),
            'last_id': str(m1.message_id),
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['success'])
        ids = [m['id'] for m in data['messages']]
        self.assertIn(str(m2.message_id), ids)
        self.assertNotIn(str(m1.message_id), ids)

    def test_poll_marks_received_as_read(self):
        msg = MessageService.send_message(sender=self.user2, conversation=self.conversation,
                                          message_type='text', content='اقرأني')
        self.client.get('/api/messenger/poll/', {
            'conversation_id': str(self.conversation.conversation_id)})
        self.assertTrue(msg.read_statuses.filter(user=self.user1).exists())

    def test_send_endpoint_returns_message_payload(self):
        resp = self.client.post('/api/messenger/send/', {
            'conversation_id': str(self.conversation.conversation_id),
            'content': 'أهلاً',
        }, content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['message']['content'], 'أهلاً')
        self.assertTrue(data['message']['is_from_me'])

    def test_unsend_api_recalls_within_window(self):
        msg = MessageService.send_message(sender=self.user1, conversation=self.conversation,
                                          message_type='text', content='سأتراجع عنها')
        resp = self.client.post(f'/api/messages/{msg.pk}/unsend/')
        self.assertEqual(resp.status_code, 200)
        msg.refresh_from_db()
        self.assertTrue(msg.is_recalled)

    def test_unsend_api_rejects_expired_window(self):
        msg = MessageService.send_message(sender=self.user1, conversation=self.conversation,
                                          message_type='text', content='متأخرة')
        ChatMessage.objects.filter(pk=msg.pk).update(
            created_at=timezone.now() - timedelta(seconds=3600))
        resp = self.client.post(f'/api/messages/{msg.pk}/unsend/')
        self.assertEqual(resp.status_code, 400)


class ScheduleDraftApiTest(MessagingMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.user1 = self.make_user('sda_u1')
        self.user2 = self.make_user('sda_u2')
        self.outsider = self.make_user('sda_out')
        self.conversation = self.make_conversation(self.user1, self.user2)
        self.client.force_login(self.user1)

    def test_schedule_api_create_list_cancel(self):
        future = (timezone.now() + timedelta(minutes=30)).isoformat()
        resp = self.client.post('/api/messaging/scheduled/', {
            'conversation_id': str(self.conversation.conversation_id),
            'content': 'جدولة عبر API',
            'scheduled_at': future,
        }, content_type='application/json')
        self.assertEqual(resp.status_code, 201)
        item_id = resp.json()['scheduled']['id']

        resp = self.client.get('/api/messaging/scheduled/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.json()['scheduled']), 1)

        resp = self.client.delete(f'/api/messaging/scheduled/{item_id}/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(ScheduledMessage.objects.get(pk=item_id).status,
                         ScheduledMessage.STATUS_CANCELLED)

    def test_schedule_api_rejects_non_participant(self):
        self.client.force_login(self.outsider)
        resp = self.client.post('/api/messaging/scheduled/', {
            'conversation_id': str(self.conversation.conversation_id),
            'content': 'لا',
            'scheduled_at': (timezone.now() + timedelta(minutes=30)).isoformat(),
        }, content_type='application/json')
        self.assertEqual(resp.status_code, 404)

    def test_reschedule_only_pending(self):
        item = ScheduledMessage.objects.create(
            conversation=self.conversation, sender=self.user1,
            content='قيد الإرسال', scheduled_at=timezone.now() + timedelta(minutes=5),
            status=ScheduledMessage.STATUS_SENT)
        new_at = (timezone.now() + timedelta(minutes=60)).isoformat()
        resp = self.client.patch(f'/api/messaging/scheduled/{item.pk}/',
                                 {'scheduled_at': new_at}, content_type='application/json')
        self.assertEqual(resp.status_code, 400)

    def test_draft_api_lifecycle(self):
        cid = str(self.conversation.conversation_id)
        resp = self.client.get('/api/messaging/draft/', {'conversation_id': cid})
        self.assertIsNone(resp.json()['draft'])

        self.client.post('/api/messaging/draft/', {'conversation_id': cid,
                                                   'content': 'مسودة'},
                         content_type='application/json')
        resp = self.client.get('/api/messaging/draft/', {'conversation_id': cid})
        self.assertEqual(resp.json()['draft']['content'], 'مسودة')

        self.client.delete('/api/messaging/draft/', {'conversation_id': cid},
                           content_type='application/json')
        resp = self.client.get('/api/messaging/draft/', {'conversation_id': cid})
        self.assertIsNone(resp.json()['draft'])
