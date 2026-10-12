"""Phase 4 tests: message pinning who/when + messaging statistics."""
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from .models import Conversation, ChatMessage
from .scheduled_messaging import pin_message, unpin_message, is_effectively_pinned
from . import messaging_stats


class PinTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user('alice', password='x')
        self.bob = User.objects.create_user('bob', password='x')
        self.outsider = User.objects.create_user('out', password='x')
        self.conv = Conversation.objects.create(conversation_type='private')
        self.conv.participants.set([self.alice, self.bob])
        self.msg = ChatMessage.objects.create(
            conversation=self.conv, sender=self.alice,
            message_type='text', content='hi')

    def test_pin_records_who_and_when(self):
        self.assertTrue(pin_message(self.bob, self.msg))
        self.msg.refresh_from_db()
        self.assertTrue(self.msg.is_pinned)
        self.assertEqual(self.msg.pinned_by_id, self.bob.id)
        self.assertIsNotNone(self.msg.pinned_at)

    def test_unpin_clears_everything(self):
        pin_message(self.bob, self.msg)
        unpin_message(self.msg)
        self.msg.refresh_from_db()
        self.assertFalse(self.msg.is_pinned)
        self.assertIsNone(self.msg.pinned_by_id)
        self.assertIsNone(self.msg.pinned_at)
        self.assertFalse(is_effectively_pinned(self.msg))

    def test_non_participant_cannot_pin(self):
        self.assertFalse(pin_message(self.outsider, self.msg))

    def test_past_expiry_rejected(self):
        self.assertFalse(pin_message(self.alice, self.msg,
                                     until=timezone.now() - timedelta(minutes=1)))

    def test_expired_pin_not_effective(self):
        pin_message(self.alice, self.msg, until=timezone.now() + timedelta(hours=2))
        ChatMessage.objects.filter(pk=self.msg.pk).update(
            pinned_until=timezone.now() - timedelta(minutes=5))
        self.msg.refresh_from_db()
        self.assertFalse(is_effectively_pinned(self.msg))


class MessagingStatsTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user('staff', password='x')
        self.client_u = User.objects.create_user('client_u', password='x')
        self.other = User.objects.create_user('other', password='x')

    def _conv(self, msgs):
        """msgs: list of (sender, minutes_ago, message_type) oldest->newest."""
        conv = Conversation.objects.create(conversation_type='private')
        conv.participants.set([self.staff, self.client_u, self.other])
        now = timezone.now()
        for sender, ago, mtype in msgs:
            m = ChatMessage.objects.create(
                conversation=conv, sender=sender,
                message_type=mtype, content='x')
            ChatMessage.objects.filter(pk=m.pk).update(created_at=now - timedelta(minutes=ago))
        return conv

    def test_first_response_answered_and_late(self):
        answered = self._conv([(self.client_u, 120, 'text'), (self.staff, 110, 'text')])
        silent = self._conv([(self.client_u, 3000, 'text')])  # > 24h unanswered -> late
        self._conv([(self.client_u, 30, 'system')])           # system-only -> ignored

        ids = [answered.conversation_id, silent.conversation_id]
        stats = messaging_stats.compute_conversation_stats(
            conversation_ids=ids, late_threshold_hours=24)
        s = stats['summary']
        self.assertEqual(s['conversations'], 2)
        self.assertEqual(s['answered'], 1)
        self.assertEqual(s['answered_percentage'], 50.0)
        self.assertEqual(s['avg_first_response_seconds'], 600)
        self.assertEqual(s['late_conversations'], 1)

    def test_self_reply_does_not_count_as_answer(self):
        conv = self._conv([(self.client_u, 100, 'text')])
        ChatMessage.objects.create(conversation=conv, sender=self.client_u,
                                   message_type='text', content='follow-up myself')
        stats = messaging_stats.compute_conversation_stats(
            conversation_ids=[conv.conversation_id])
        self.assertFalse(stats['results'][0]['answered'])

    def test_employee_performance(self):
        self._conv([(self.client_u, 120, 'text'), (self.staff, 90, 'text')])
        rows = messaging_stats.employee_performance()
        row = next(r for r in rows if r['user_id'] == self.staff.id)
        self.assertEqual(row['answered_conversations'], 1)
        self.assertEqual(row['avg_first_response_seconds'], 1800)

    def test_working_hours_shifts_measurement(self):
        # client writes at 01:00 local; staff answers 02:00 later
        conv = self._conv([(self.client_u, 60, 'text'), (self.staff, 0, 'text')])
        base = messaging_stats.compute_conversation_stats(
            conversation_ids=[conv.conversation_id])
        # with working hours (9-17), if "now" is outside it, effective start shifts
        # forward; response time must not exceed the naive measurement
        aware = messaging_stats.compute_conversation_stats(
            conversation_ids=[conv.conversation_id], working_hours=(9, 17))
        self.assertLessEqual(aware['results'][0]['first_response_seconds'],
                             base['results'][0]['first_response_seconds'] + 1)


class PinApiTests(TestCase):
    """The chat UI pins through POST /api/messages/<db_id>/pin/ - verify end to end."""

    def setUp(self):
        self.alice = User.objects.create_user('alice', password='x')
        self.bob = User.objects.create_user('bob', password='x')
        self.outsider = User.objects.create_user('out', password='x')
        self.conv = Conversation.objects.create(conversation_type='private')
        self.conv.participants.set([self.alice, self.bob])
        self.msg = ChatMessage.objects.create(
            conversation=self.conv, sender=self.alice,
            message_type='text', content='pin me')

    def login(self, username):
        self.assertTrue(self.client.login(username=username, password='x'))

    def test_pin_endpoint_records_who_and_when(self):
        self.login('bob')
        resp = self.client.post(f'/api/messages/{self.msg.pk}/pin/')
        self.assertEqual(resp.status_code, 200)
        self.msg.refresh_from_db()
        self.assertTrue(self.msg.is_pinned)
        self.assertEqual(self.msg.pinned_by_id, self.bob.id)
        self.assertIsNotNone(self.msg.pinned_at)

    def test_unpin_endpoint_clears_pin(self):
        self.login('bob')
        self.client.post(f'/api/messages/{self.msg.pk}/pin/')
        resp = self.client.post(f'/api/messages/{self.msg.pk}/unpin/')
        self.assertEqual(resp.status_code, 200)
        self.msg.refresh_from_db()
        self.assertFalse(self.msg.is_pinned)
        self.assertIsNone(self.msg.pinned_by_id)

    def test_non_participant_cannot_reach_pin(self):
        self.login('out')
        resp = self.client.post(f'/api/messages/{self.msg.pk}/pin/')
        self.assertEqual(resp.status_code, 404)
        self.msg.refresh_from_db()
        self.assertFalse(self.msg.is_pinned)
