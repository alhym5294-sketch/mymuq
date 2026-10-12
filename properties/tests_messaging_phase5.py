"""
Phase 5: full working-cycle integration tests.

Covers the real chain: property ad -> chat -> instant delivery + notification ->
employee reply + CRM note invisible to the client -> duplicate suppression ->
read/response times -> WebSocket outage fallback (HTTP path keeps working and
still broadcasts) -> no cross-user or cross-office access.
"""
import json
import uuid
from datetime import timedelta
from unittest import mock

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone

from . import messaging_notifications, realtime
from .message_service import MessageService
from .models import (
    Broker, ChatMessage, Conversation, CRMInternalNote, MessageReadStatus,
    NotificationRecipient, Office, Property)
from .messaging_stats import compute_conversation_stats


def _unique():
    return uuid.uuid4().hex[:8]


class FullCycleTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client_user = User.objects.create_user('client', password='x')
        self.employee = User.objects.create_user('employee', password='x')
        self.outsider = User.objects.create_user('outsider', password='x')

        self.office = Office.objects.create(
            name='مكتب التكامل', owner=self.employee,
            short_link=f'off-{_unique()}',
            search_number=f'I{uuid.uuid4().int % 10**8:08d}')
        Broker.objects.create(user=self.employee, office=self.office,
                              role='main', office_name='emp', phone='2001')

        self.property = Property.objects.create(
            title='شقة للتكامل', type='apartment', district='d',
            location='l', price=250000, phone='0599',
            slug=f'prop-{_unique()}', status='published')

        self.conv = Conversation.objects.create(
            conversation_type='private', name='full-cycle')
        self.conv.participants.set([self.client_user, self.employee])

    def login(self, username):
        self.assertTrue(self.client.login(username=username, password='x'))

    # ---- 1..4: ad -> chat -> instant delivery -> notification ----

    def test_property_chat_instant_delivery_and_notification(self):
        self.login('client')
        # broadcasts + notifications are registered with transaction.on_commit()
        with self.captureOnCommitCallbacks(execute=True):
            resp = self.client.post(
                f'/api/conversations/{self.conv.conversation_id}/messages/',
                data={'content': 'هل العقار ما زال متاحًا؟',
                      'client_id': str(uuid.uuid4())})
        self.assertEqual(resp.status_code, 200)
        body = json.loads(resp.content)
        self.assertIn('message', body)
        msg = ChatMessage.objects.get(pk=body['message']['db_id'])
        self.assertEqual(msg.sender_id, self.client_user.id)

        # instant delivery hooks fired for this message (WS broadcast + notification)
        recipients = NotificationRecipient.objects.filter(
            notification__metadata__message_id=str(msg.message_id))
        recipient_users = {r.user_id for r in recipients}
        self.assertIn(self.employee.id, recipient_users)
        self.assertNotIn(self.client_user.id, recipient_users)

        # polling fallback read: GET returns the message chronologically
        resp = self.client.get(
            f'/api/conversations/{self.conv.conversation_id}/messages/')
        results = json.loads(resp.content)['results']
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['content'], msg.content)

    # ---- 5: employee reply + CRM note invisible to the client ----

    def test_employee_reply_and_crm_note_stays_internal(self):
        client_msg = MessageService.send_message(
            sender=self.client_user, conversation=self.conv,
            message_type='text', content='سؤال عن سعر الشقة')

        lead_id = self._create_lead_for_client()

        self.login('employee')
        resp = self.client.post(
            f'/api/conversations/{self.conv.conversation_id}/messages/',
            data={'content': 'النهاردة نقدر نرتب معاينة',
                  'client_id': str(uuid.uuid4())})
        self.assertEqual(resp.status_code, 200)

        note_text = f'ملاحظة داخلية سرية-{_unique()}'
        resp = self.client.post(f'/api/office/crm/leads/{lead_id}/notes/',
                                data=json.dumps({'text': note_text}),
                                content_type='application/json')
        self.assertEqual(resp.status_code, 201)

        # note exists only as CRMInternalNote; never a chat message
        self.assertTrue(CRMInternalNote.objects.filter(
            contact_id=lead_id, text=note_text).exists())
        self.assertFalse(
            ChatMessage.objects.filter(
                conversation=self.conv, content=note_text).exists())

        # the client reads the conversation: sees reply, not the note
        self.login('client')
        resp = self.client.get(
            f'/api/conversations/{self.conv.conversation_id}/messages/')
        contents = [m['content'] for m in json.loads(resp.content)['results']]
        self.assertIn('النهاردة نقدر نرتب معاينة', contents)
        self.assertNotIn(note_text, contents)

        # no CRM endpoint exposes the note to the client
        resp = self.client.get(f'/api/office/crm/leads/{lead_id}/')
        self.assertIn(resp.status_code, (403, 404))

    def _create_lead_for_client(self):
        self.login('employee')
        resp = self.client.post('/api/office/crm/leads/', data=json.dumps({
            'name': 'عميل التكامل', 'phone': '0511',
            'email': f'lead-{_unique()}@x',
            'conversation_id': str(self.conv.conversation_id),
        }), content_type='application/json')
        self.assertEqual(resp.status_code, 201)
        return json.loads(resp.content)['contact']['id']

    # ---- 6: duplicate suppressed (same client_message_id) ----

    def test_duplicate_http_send_is_suppressed_and_returns_original(self):
        self.login('client')
        cid = str(uuid.uuid4())
        url = f'/api/conversations/{self.conv.conversation_id}/messages/'
        r1 = self.client.post(url, data={'content': 'رسالة واحدة', 'client_id': cid})
        r2 = self.client.post(url, data={'content': 'رسالة واحدة', 'client_id': cid})
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        id1 = json.loads(r1.content)['message']['message_id']
        id2 = json.loads(r2.content)['message']['message_id']
        self.assertEqual(id1, id2)
        self.assertEqual(ChatMessage.objects.filter(
            conversation=self.conv, client_message_id=cid).count(), 1)

    # ---- 7: read + response times from real events ----

    def test_read_receipts_and_first_response_time(self):
        t0 = timezone.now()
        m1 = MessageService.send_message(
            sender=self.client_user, conversation=self.conv,
            message_type='text', content='استفسار')
        ChatMessage.objects.filter(pk=m1.pk).update(created_at=t0)
        m2 = MessageService.send_message(
            sender=self.employee, conversation=self.conv,
            message_type='text', content='رد سريع')
        ChatMessage.objects.filter(pk=m2.pk).update(
            created_at=t0 + timedelta(seconds=300))

        self.login('employee')
        # the DRF conversation action (url_path keeps the underscores)
        resp = self.client.post(
            f'/api/conversations/{self.conv.conversation_id}/mark_as_read/')
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(MessageReadStatus.objects.filter(
            user=self.employee, message=m1).exists())

        stats = compute_conversation_stats([self.conv.conversation_id])
        summary = stats['summary']
        self.assertEqual(summary['conversations'], 1)
        self.assertEqual(summary['answered'], 1)
        self.assertEqual(summary['avg_first_response_seconds'], 300)
        self.assertEqual(summary['late_conversations'], 0)

    # ---- 8: WebSocket outage -> fallback without loss ----

    @override_settings(USE_WEBSOCKETS=False)
    def test_http_send_still_works_and_broadcast_hooks_run_when_ws_down(self):
        self.login('client')
        # capture must be the innermost context: it flushes callbacks on exit, and the
        # mock has to still be active at that point.
        with mock.patch.object(messaging_notifications, 'dispatch_new_message') as dn, \
                self.captureOnCommitCallbacks(execute=True):
            resp = self.client.post(
                f'/api/conversations/{self.conv.conversation_id}/messages/',
                data={'content': 'وقت انقطاع الـ WS', 'client_id': str(uuid.uuid4())})
        self.assertEqual(resp.status_code, 200)
        # nothing lost: message is in the DB and readable via polling
        self.assertTrue(ChatMessage.objects.filter(
            conversation=self.conv, content='وقت انقطاع الـ WS').exists())
        # delivery/notification hooks were still attempted through the service layer
        self.assertTrue(dn.called)
        # with WS down the broadcast is a safe no-op (no exception, returns False)
        self.assertFalse(realtime.broadcast_message_created(
            ChatMessage.objects.filter(conversation=self.conv).first()))

    # ---- 9: no cross-user / cross-office access ----

    def test_outsider_cannot_read_conversation(self):
        MessageService.send_message(
            sender=self.client_user, conversation=self.conv,
            message_type='text', content='خاص جداً')
        self.login('outsider')
        resp = self.client.get(
            f'/api/conversations/{self.conv.conversation_id}/messages/')
        self.assertIn(resp.status_code, (403, 404))

    def test_outsider_cannot_send_into_conversation(self):
        self.login('outsider')
        resp = self.client.post(
            f'/api/conversations/{self.conv.conversation_id}/messages/',
            data={'content': 'تطفل', 'client_id': str(uuid.uuid4())})
        self.assertIn(resp.status_code, (400, 403, 404))
        self.assertFalse(ChatMessage.objects.filter(content='تطفل').exists())

    def test_second_office_cannot_see_first_office_lead(self):
        lead_id = self._create_lead_for_client()
        other_mgr = User.objects.create_user('other_mgr', password='x')
        other_office = Office.objects.create(
            name='مكتب آخر', owner=other_mgr,
            short_link=f'off2-{_unique()}',
            search_number=f'J{uuid.uuid4().int % 10**8:08d}')
        Broker.objects.create(user=other_mgr, office=other_office,
                              role='main', office_name='om', phone='2002')
        self.login('other_mgr')
        resp = self.client.get(f'/api/office/crm/leads/{lead_id}/')
        self.assertEqual(resp.status_code, 404)
