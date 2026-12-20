"""Tests for the guest (no-login) chat and the per-property QR link.

Covers: session creation from the public property page, guest posting rules,
capability-token boundaries, the broker side of the thread, and QR permissions.
"""

import uuid
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .guest_chat import (
    MAX_CONTENT_LENGTH, SEND_LIMIT_PER_MINUTE, START_LIMIT_PER_HOUR,
    resolve_property_broker)
from .message_service import MessageService, serialize_chat_message
from .models import (
    Broker, ChatMessage, Conversation, GuestChatSession, MessageReadStatus,
    NotificationRecipient, Office, Property)


def _unique():
    return uuid.uuid4().hex[:8]


class GuestChatMixin:
    PASSWORD = 'guest-pass'

    def make_user(self, username):
        return User.objects.create_user(username=username, password=self.PASSWORD)

    def make_property(self, broker=None, owner=None, **extra):
        defaults = {
            'title': 'دار للضيف', 'type': 'apartment', 'district': 'حي',
            'location': 'بغداد', 'city': 'بغداد', 'governorate': 'بغداد',
            'price': 250000, 'phone': '0700000000',
            'slug': f'guest-{_unique()}', 'status': 'available',
            'broker': broker, 'owner': owner,
        }
        defaults.update(extra)
        return Property.objects.create(**defaults)

    def setUp(self):
        cache.clear()
        self.broker_user = self.make_user(f'gbroker_{_unique()}')
        self.guest_office_user = self.make_user(f'goffice_{_unique()}')
        self.outsider = self.make_user(f'gout_{_unique()}')
        self.office = Office.objects.create(
            name='مكتب الضيف', owner=self.broker_user,
            short_link=f'go-{_unique()}',
            search_number=f'G{uuid.uuid4().int % 10**8:08d}')
        self.broker = Broker.objects.create(
            user=self.broker_user, office=self.office, role='main',
            office_name='م', phone='4001')
        Broker.objects.create(
            user=self.guest_office_user, office=self.office, role='sub',
            office_name='س', phone='4002')
        self.property = self.make_property(broker=self.broker,
                                           owner=self.broker_user)

    def login(self, user):
        self.assertTrue(self.client.login(username=user.username,
                                          password=self.PASSWORD))

    def start_session(self, name='زائر تجريبي', phone='07001112233',
                      prop=None, extra=None):
        data = {'guest_name': name, 'guest_phone': phone, 'source': 'page'}
        data.update(extra or {})
        return self.client.post(
            reverse('guest_chat_start',
                    kwargs={'slug': (prop or self.property).slug}), data)

    def make_session(self, **kwargs):
        kwargs.setdefault('guest_name', 'زائر')
        kwargs.setdefault('broker', self.broker_user)
        kwargs.setdefault('property', self.property)
        kwargs.setdefault('conversation', Conversation.objects.create(
            conversation_type=Conversation.TYPE_GUEST, name='زائر: زائر'))
        return GuestChatSession.objects.create(**kwargs)


class GuestStartTests(GuestChatMixin, TestCase):
    def test_start_creates_session_and_redirects_to_token_page(self):
        resp = self.start_session(name='أبو محمد')
        self.assertEqual(resp.status_code, 302)
        session = GuestChatSession.objects.get(guest_name='أبو محمد')
        self.assertEqual(resp.url, f'/g/{session.token}/')
        self.assertEqual(session.broker, self.broker_user)
        self.assertEqual(session.property, self.property)
        self.assertTrue(session.is_active)

        conversation = session.conversation
        self.assertEqual(conversation.conversation_type, Conversation.TYPE_GUEST)
        self.assertTrue(conversation.participants.filter(pk=self.broker_user.pk).exists())
        self.assertIn('أبو محمد', conversation.name)

    def test_start_writes_opening_system_and_property_card(self):
        self.start_session(name='زينب')
        session = GuestChatSession.objects.get(guest_name='زينب')
        kinds = list(session.conversation.chat_messages
                     .values_list('message_type', flat=True))
        self.assertIn('system', kinds)
        self.assertIn('property', kinds)
        card = session.conversation.chat_messages.get(message_type='property')
        self.assertEqual(card.property, self.property)
        self.assertIsNone(card.sender)

    def test_start_requires_name(self):
        resp = self.client.post(
            reverse('guest_chat_start', kwargs={'slug': self.property.slug}),
            {'guest_name': ''})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(GuestChatSession.objects.count(), 0)

    def test_start_rejects_malformed_phone(self):
        self.start_session(phone='abc!!')
        self.assertEqual(GuestChatSession.objects.count(), 0)

    def test_start_honeypot_blocks_bots(self):
        self.start_session(extra={'website': 'http://spam.example'})
        self.assertEqual(GuestChatSession.objects.count(), 0)

    def test_start_rejects_unknown_source_value(self):
        self.start_session(extra={'source': 'evil'})
        session = GuestChatSession.objects.get()
        self.assertEqual(session.source, GuestChatSession.SOURCE_PAGE)

    def test_start_falls_back_to_owner_when_no_broker(self):
        prop = self.make_property(broker=None, owner=self.outsider)
        self.start_session(prop=prop)
        session = GuestChatSession.objects.get(property=prop)
        self.assertEqual(session.broker, self.outsider)

    def test_start_is_blocked_when_property_has_no_contact(self):
        prop = self.make_property(broker=None, owner=None)
        self.start_session(prop=prop)
        self.assertEqual(GuestChatSession.objects.count(), 0)

    def test_start_get_is_not_allowed(self):
        resp = self.client.get(
            reverse('guest_chat_start', kwargs={'slug': self.property.slug}))
        self.assertEqual(resp.status_code, 405)

    def test_start_is_throttled_per_ip_and_property(self):
        for _ in range(START_LIMIT_PER_HOUR):
            self.start_session(name=f'زائر{_unique()}')
        created = GuestChatSession.objects.count()
        self.start_session(name='مفرط')
        self.assertEqual(GuestChatSession.objects.count(), created)

    def test_resolve_property_broker_prefers_listing_broker(self):
        self.assertEqual(resolve_property_broker(self.property), self.broker_user)


class GuestPageTests(GuestChatMixin, TestCase):
    def test_page_renders_without_login(self):
        self.start_session(name='سالم')
        session = GuestChatSession.objects.get(guest_name='سالم')
        resp = self.client.get(f'/g/{session.token}/')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'سالم')
        # جلسة جديدة نشطة: نموذج الكتابة ظاهر للزائر المتصل بدون حساب
        self.assertIn('name="content"', resp.content.decode('utf-8'))

    def test_unknown_token_is_404(self):
        resp = self.client.get(f'/g/{uuid.uuid4()}/')
        self.assertEqual(resp.status_code, 404)

    def test_malformed_token_is_404_not_500(self):
        resp = self.client.get('/g/not-a-uuid/')
        self.assertEqual(resp.status_code, 404)

    def test_closed_session_shows_notice_and_hides_form(self):
        session = self.make_session()
        session.close()
        resp = self.client.get(f'/g/{session.token}/')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'مغلقة')
        self.assertNotIn('name="content"', resp.content.decode('utf-8'))

    def test_expired_session_is_not_active(self):
        session = self.make_session(expires_at=timezone.now() - timedelta(minutes=1))
        self.assertFalse(session.is_active)
        resp = self.client.get(f'/g/{session.token}/')
        self.assertContains(resp, 'انتهت صلاحية')
        self.assertNotIn('name="content"', resp.content.decode('utf-8'))


class GuestSendTests(GuestChatMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.start_session(name='ريم')
        self.session = GuestChatSession.objects.get(guest_name='ريم')
        self.send_url = f'/g/{self.session.token}/send/'

    def test_guest_message_has_no_sender_and_is_bound_to_session(self):
        resp = self.client.post(self.send_url, {'content': 'هل الدار ما زالت متاحة؟'})
        self.assertEqual(resp.status_code, 302)
        message = ChatMessage.objects.get(conversation=self.session.conversation,
                                         content='هل الدار ما زالت متاحة؟')
        self.assertIsNone(message.sender)
        self.assertEqual(message.guest_session, self.session)
        self.session.refresh_from_db()
        self.assertEqual(self.session.message_count, 1)
        self.assertIsNotNone(self.session.conversation.last_message_at)

    def test_empty_message_is_not_stored(self):
        before = ChatMessage.objects.filter(
            conversation=self.session.conversation).count()
        self.client.post(self.send_url, {'content': '   '})
        self.assertEqual(ChatMessage.objects.filter(
            conversation=self.session.conversation).count(), before)

    def test_oversized_message_is_not_stored(self):
        before = ChatMessage.objects.filter(
            conversation=self.session.conversation).count()
        self.client.post(self.send_url, {'content': 'ا' * (MAX_CONTENT_LENGTH + 1)})
        self.assertEqual(ChatMessage.objects.filter(
            conversation=self.session.conversation).count(), before)

    def test_send_blocked_after_session_closes(self):
        self.session.close()
        self.client.post(self.send_url, {'content': 'رسالة بعد الإغلاق'})
        self.assertFalse(ChatMessage.objects.filter(
            content='رسالة بعد الإغلاق').exists())

    def test_send_is_throttled_per_minute(self):
        for i in range(SEND_LIMIT_PER_MINUTE):
            self.client.post(self.send_url, {'content': f'رسالة {i}'})
        self.client.post(self.send_url, {'content': 'رسالة زائدة'})
        self.assertFalse(ChatMessage.objects.filter(content='رسالة زائدة').exists())

    def test_send_get_is_not_allowed(self):
        self.assertEqual(self.client.get(self.send_url).status_code, 405)

    def test_close_endpoint_stops_thread(self):
        resp = self.client.post(f'/g/{self.session.token}/close/')
        self.assertEqual(resp.status_code, 302)
        self.session.refresh_from_db()
        self.assertTrue(self.session.is_closed)
        self.assertIsNotNone(self.session.closed_at)


class GuestMessagesApiTests(GuestChatMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.start_session(name='نور')
        self.session = GuestChatSession.objects.get(guest_name='نور')

    def test_messages_endpoint_returns_broker_reply(self):
        MessageService.send_message(sender=self.broker_user,
                                    conversation=self.session.conversation,
                                    message_type='text', content='أهلاً، نعم متاحة')
        resp = self.client.get(f'/g/{self.session.token}/messages/')
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertTrue(payload['success'])
        contents = [m['content'] for m in payload['messages']]
        self.assertIn('أهلاً، نعم متاحة', contents)
        self.assertTrue(payload['can_send'])

    def test_messages_since_returns_only_newer_rows(self):
        last_seen = ChatMessage.objects.filter(
            conversation=self.session.conversation).order_by('id').last()
        MessageService.send_message(sender=self.broker_user,
                                    conversation=self.session.conversation,
                                    message_type='text', content='جديدة')
        resp = self.client.get(
            f'/g/{self.session.token}/messages/?since={last_seen.message_id}')
        contents = [m['content'] for m in resp.json()['messages']]
        self.assertEqual(contents, ['جديدة'])

    def test_messages_since_with_unknown_id_returns_everything(self):
        resp = self.client.get(
            f'/g/{self.session.token}/messages/?since={uuid.uuid4()}')
        self.assertEqual(resp.status_code, 200)
        self.assertGreater(len(resp.json()['messages']), 0)

    def test_messages_rejects_invalid_since(self):
        resp = self.client.get(f'/g/{self.session.token}/messages/?since=garbage')
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()['success'])

    def test_messages_endpoint_is_get_only(self):
        resp = self.client.post(f'/g/{self.session.token}/messages/')
        self.assertEqual(resp.status_code, 405)

    def test_unknown_token_messages_are_404(self):
        self.assertEqual(self.client.get(f'/g/{uuid.uuid4()}/messages/').status_code, 404)


class BrokerSideTests(GuestChatMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.start_session(name='حيدر')
        self.session = GuestChatSession.objects.get(guest_name='حيدر')

    def test_guest_thread_appears_in_broker_messenger(self):
        self.login(self.broker_user)
        resp = self.client.get('/api/conversations/')
        self.assertEqual(resp.status_code, 200, resp.content)
        rows = resp.json()
        conversations = rows.get('conversations') or rows.get('results') or rows
        match = [c for c in conversations
                 if str(c.get('conversation_id')) == str(self.session.conversation.conversation_id)]
        self.assertTrue(match)
        self.assertTrue(match[0]['is_guest'])
        self.assertIn('حيدر', match[0]['name'])

    def test_guest_thread_is_listed_on_messenger_page(self):
        """محادثة الضيف بلا طرف ثانٍ، لذا كانت تسقط من قائمة الماسنجر."""
        MessageService.send_guest_message(self.session, 'هل الدار متاحة؟')
        self.login(self.broker_user)
        resp = self.client.get('/dashboard/messages/')
        self.assertEqual(resp.status_code, 200, resp.content[:400])
        html = resp.content.decode('utf-8')
        self.assertIn('زائر: حيدر', html)
        self.assertIn('guest-pill', html)

    def test_opening_thread_records_guest_message_as_read(self):
        MessageService.send_guest_message(self.session, 'رسالة للقراءة')
        self.login(self.broker_user)
        resp = self.client.get(
            '/dashboard/messages/?conversation_id=%s'
            % self.session.conversation.conversation_id)
        self.assertEqual(resp.status_code, 200, resp.content[:400])
        message = ChatMessage.objects.get(content='رسالة للقراءة')
        self.assertTrue(MessageReadStatus.objects.filter(
            message=message, user=self.broker_user,
            read_at__isnull=False).exists())

    def test_message_payload_marks_guest_and_keeps_sender_null(self):
        MessageService.send_guest_message(self.session, 'سعر الدار؟')
        reply = MessageService.send_message(sender=self.broker_user,
                                            conversation=self.session.conversation,
                                            message_type='text', content='350 مليون')
        guest_message = ChatMessage.objects.get(content='سعر الدار؟')

        payload = serialize_chat_message(guest_message, for_user=self.broker_user)
        self.assertTrue(payload['is_guest'])
        self.assertEqual(payload['sender_name'], 'حيدر')
        self.assertFalse(payload['is_from_me'])

        broker_payload = serialize_chat_message(reply, for_user=self.broker_user)
        self.assertFalse(broker_payload['is_guest'])
        self.assertTrue(broker_payload['is_from_me'])

    def test_api_message_payload_exposes_guest_fields(self):
        MessageService.send_guest_message(self.session, 'هل يمكن الزيارة اليوم؟')
        message = ChatMessage.objects.get(content='هل يمكن الزيارة اليوم؟')
        self.login(self.broker_user)
        resp = self.client.get(
            f'/api/conversations/{self.session.conversation.conversation_id}/messages/')
        self.assertEqual(resp.status_code, 200, resp.content)
        rows = resp.json().get('results') or resp.json()
        row = [m for m in rows if m['message_id'] == str(message.message_id)][0]
        self.assertTrue(row['is_guest'])
        self.assertEqual(row['guest_name'], 'حيدر')
        self.assertIsNone(row['sender_id'])

    def test_outsider_cannot_read_guest_thread(self):
        MessageService.send_guest_message(self.session, 'سر صغير')
        self.login(self.outsider)
        resp = self.client.get(
            f'/api/conversations/{self.session.conversation.conversation_id}/messages/')
        self.assertIn(resp.status_code, (404, 403))
        if resp.status_code == 200:
            self.assertNotIn('سر صغير', str(resp.content))

    def test_plain_system_message_is_not_marked_guest(self):
        system_message = ChatMessage.objects.create(
            conversation=self.session.conversation, sender=None,
            message_type=ChatMessage.TYPE_SYSTEM, content='تم إغلاق المحادثة')
        payload = serialize_chat_message(system_message)
        self.assertFalse(payload['is_guest'])
        self.assertEqual(payload['sender_name'], 'النظام')

    def test_opening_property_card_serializes_without_image_crash(self):
        """Property صورته عبر get_main_image() وليس عبر حقل main_image."""
        card = self.session.conversation.chat_messages.get(message_type='property')
        payload = serialize_chat_message(card)
        self.assertIn('property_data', payload)
        self.assertEqual(payload['property_data']['url'],
                         f'/property/{self.property.slug}/')
        self.assertTrue(payload['is_guest'])

    def test_broker_notification_names_the_guest(self):
        # _announce مربوط بـ on_commit، والاختبار داخل معاملة لا تُلتزم
        with self.captureOnCommitCallbacks(execute=True):
            MessageService.send_guest_message(self.session, 'هل يمكن المساعدة؟')
        self.assertTrue(NotificationRecipient.objects.filter(
            user=self.broker_user,
            notification__description__contains='زائر: حيدر').exists())


class PropertyQrTests(GuestChatMixin, TestCase):
    def test_anonymous_is_redirected_to_login(self):
        resp = self.client.get(
            reverse('property_qr', kwargs={'slug': self.property.slug}))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/login/', resp.url)

    def test_owner_gets_png(self):
        self.login(self.broker_user)
        resp = self.client.get(
            reverse('property_qr', kwargs={'slug': self.property.slug}))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp['Content-Type'], 'image/png')
        self.assertGreater(len(resp.content), 200)

    def test_office_member_gets_png(self):
        self.login(self.guest_office_user)
        resp = self.client.get(
            reverse('property_qr', kwargs={'slug': self.property.slug}))
        self.assertEqual(resp.status_code, 200)

    def test_unrelated_user_gets_404(self):
        self.login(self.outsider)
        resp = self.client.get(
            reverse('property_qr', kwargs={'slug': self.property.slug}))
        self.assertEqual(resp.status_code, 404)

    def test_unknown_slug_gets_404(self):
        self.login(self.broker_user)
        resp = self.client.get(reverse('property_qr', kwargs={'slug': f'no-{_unique()}'}))
        self.assertEqual(resp.status_code, 404)
