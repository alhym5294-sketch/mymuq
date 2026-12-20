"""
Tests for document_sharing: version upload/history, permission gates,
messenger document-card sharing and serializer payload.
"""
import json
import shutil
import tempfile
import uuid

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .document_sharing import can_manage_document, can_view_document
from .message_service import MessageService, serialize_chat_message
from .models import (
    Broker, ChatMessage, Conversation, Office, Property, PropertyDocument,
)

SHARE_URL = '/api/messaging/documents/share/'


def _unique():
    return uuid.uuid4().hex[:8]


def _pdf(name='scan.pdf'):
    return SimpleUploadedFile(name, b'%PDF-1.4 fake content', 'application/pdf')


class DocMixin:
    def setUp(self):
        self._media_dir = tempfile.mkdtemp()
        self._media_override = override_settings(MEDIA_ROOT=self._media_dir)
        self._media_override.enable()
        cache.clear()
        self.owner = User.objects.create_user(username=f'doc_own_{_unique()}', password='x')
        self.member = User.objects.create_user(username=f'doc_mem_{_unique()}', password='x')
        self.outsider = User.objects.create_user(username=f'doc_out_{_unique()}', password='x')

        office = Office.objects.create(
            name='مكتب الوثائق', owner=self.owner, short_link=f'd{_unique()}',
            search_number=f'D{uuid.uuid4().int % 10**8:08d}')
        broker = Broker.objects.create(user=self.owner, office=office,
                                       role='main', office_name='sn', phone='3002')
        self.property = Property.objects.create(
            title='عقار الوثائق', type='apartment', district='d', location='l',
            price=100000, phone='0599', slug=f'doc-{_unique()}', status='available',
            broker=broker, owner=self.owner)
        self.document = PropertyDocument.objects.create(
            property=self.property, document_type='ownership', title='صك ملكية',
            file=_pdf('original.pdf'), visibility='private', uploaded_by=self.owner)
        self.conv = Conversation.objects.create(conversation_type='private')
        self.conv.participants.set([self.owner, self.member])

    def tearDown(self):
        self._media_override.disable()
        shutil.rmtree(self._media_dir, ignore_errors=True)
        super().tearDown()

    def login(self, user):
        self.assertTrue(self.client.login(username=user.username, password='x'))

    def versions_url(self, create=False):
        url = reverse('document-versions', kwargs={'document_id': self.document.pk})
        return url + 'create/' if create else url


class VersionApiTest(DocMixin, TestCase):
    def test_anonymous_blocked(self):
        resp = self.client.get(self.versions_url())
        self.assertIn(resp.status_code, (401, 302))

    def test_outsider_cannot_view_private_versions(self):
        self.login(self.outsider)
        resp = self.client.get(self.versions_url())
        self.assertEqual(resp.status_code, 403)

    def test_upload_creates_v1_history_and_bumps_current(self):
        self.login(self.owner)
        resp = self.client.post(self.versions_url(create=True),
                                {'file': _pdf(), 'note': 'مسح أجود'})
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json()['version_number'], 2)
        self.document.refresh_from_db()
        numbers = list(self.document.versions.values_list('version_number', flat=True))
        self.assertCountEqual(numbers, [1, 2])
        v1 = self.document.versions.get(version_number=1)
        self.assertEqual(v1.note, 'النسخة الأصلية')
        v2 = self.document.versions.get(version_number=2)
        self.assertEqual(self.document.file, v2.file)
        self.assertEqual(len(v2.file_hash), 64)

        listing = self.client.get(self.versions_url()).json()
        self.assertEqual(len(listing['versions']), 2)

    def test_second_upload_increments(self):
        self.login(self.owner)
        self.client.post(self.versions_url(create=True), {'file': _pdf('a.pdf')})
        resp = self.client.post(self.versions_url(create=True), {'file': _pdf('b.pdf')})
        self.assertEqual(resp.json()['version_number'], 3)

    def test_bad_extension_rejected(self):
        self.login(self.owner)
        resp = self.client.post(self.versions_url(create=True),
                                {'file': SimpleUploadedFile('evil.exe', b'MZ',
                                                             'application/x-msdownload')})
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(self.document.versions.count(), 0)

    def test_non_manager_upload_forbidden(self):
        self.login(self.outsider)
        resp = self.client.post(self.versions_url(create=True), {'file': _pdf()})
        self.assertEqual(resp.status_code, 403)


class SharingTest(DocMixin, TestCase):
    def test_participant_shares_document_card(self):
        self.document.visibility = 'authenticated'
        self.document.save(update_fields=['visibility'])
        self.login(self.member)
        resp = self.client.post(SHARE_URL, json.dumps({
            'conversation_id': str(self.conv.conversation_id),
            'document_id': self.document.pk}), content_type='application/json')
        self.assertEqual(resp.status_code, 200, resp.content)
        msg = ChatMessage.objects.get(message_id=resp.json()['message_id'])
        self.assertEqual(msg.message_type, 'document')
        self.assertEqual(msg.document_id, self.document.pk)

        data = serialize_chat_message(msg, for_user=self.owner)
        card = data['document_data']
        self.assertEqual(card['title'], 'صك ملكية')
        self.assertTrue(card['can_view'])

    def test_non_participant_cannot_share(self):
        self.login(self.outsider)
        resp = self.client.post(SHARE_URL, json.dumps({
            'conversation_id': str(self.conv.conversation_id),
            'document_id': self.document.pk}), content_type='application/json')
        self.assertEqual(resp.status_code, 403)

    def test_private_document_blocks_sharing_even_for_participant(self):
        self.login(self.member)
        resp = self.client.post(SHARE_URL, json.dumps({
            'conversation_id': str(self.conv.conversation_id),
            'document_id': self.document.pk}), content_type='application/json')
        self.assertEqual(resp.status_code, 403)

    def test_anonymous_share_401(self):
        resp = self.client.post(SHARE_URL, json.dumps({
            'conversation_id': str(self.conv.conversation_id),
            'document_id': self.document.pk}), content_type='application/json')
        self.assertEqual(resp.status_code, 401)


class PermissionRuleTest(DocMixin, TestCase):
    def test_visibility_rules(self):
        self.assertTrue(can_view_document(self.owner, self.document))
        self.assertFalse(can_view_document(self.member, self.document))
        admin = User.objects.create_superuser(username=f'adm_{_unique()}',
                                              email='a@a.co', password='x')
        self.assertTrue(can_view_document(admin, self.document))

    def test_conversation_member_gains_manage_after_share(self):
        self.assertFalse(can_manage_document(self.member, self.document))
        MessageService.send_message(
            sender=self.owner, conversation=self.conv, message_type='document',
            content='مستند: صك ملكية', document=self.document)
        self.assertTrue(can_manage_document(self.member, self.document))
