"""
Tests for the /api/v1/notifications/ inbox (recipient-based NotificationViewSet):
user scoping, unread/archived filters, mark_read/mark_all_read/archive,
unread_count, and the v1 envelope contract.
"""
from unittest import mock
from uuid import uuid4

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from .models import Notification, NotificationRecipient


LIST_URL = '/api/v1/notifications/'


class NotifMixin:
    def setUp(self):
        cache.clear()
        super().setUp()

    def make_user(self, tag):
        return User.objects.create_user(
            username=f'n1_{tag}_{uuid4().hex[:8]}',
            email=f'{tag}@example.com', password='testpass123')

    def make_notif(self, user, title='إشعار', **rec_kw):
        n = Notification.objects.create(
            title=title, description='body',
            notification_type='info', priority='normal',
            icon='bell', button_link='https://example.com/x',
            metadata={'k': 1})
        r = NotificationRecipient.objects.create(notification=n, user=user, **rec_kw)
        return n, r


class InboxListTest(NotifMixin, TestCase):
    def test_anonymous_rejected(self):
        resp = APIClient().get(LIST_URL)
        self.assertIn(resp.status_code, (401, 403))

    def test_list_returns_only_own_inbox_in_envelope(self):
        me = self.make_user('me')
        other = self.make_user('other')
        self.make_notif(me, title='mine-1')
        self.make_notif(me, title='mine-2')
        self.make_notif(other, title='theirs')
        c = APIClient()
        c.force_authenticate(user=me)
        resp = c.get(LIST_URL)
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body['success'])
        self.assertIn('data', body)
        titles = sorted(item['title'] for item in body['data'])
        self.assertEqual(titles, ['mine-1', 'mine-2'])

    def test_serializer_fields(self):
        me = self.make_user('fields')
        _, r = self.make_notif(me)
        c = APIClient()
        c.force_authenticate(user=me)
        item = c.get(LIST_URL).json()['data'][0]
        self.assertEqual(item['id'], r.id)
        self.assertEqual(item['message'], 'body')
        self.assertEqual(item['link'], 'https://example.com/x')
        self.assertEqual(item['metadata'], {'k': 1})
        self.assertFalse(item['is_read'])

    def test_unread_and_archived_filters(self):
        me = self.make_user('filters')
        self.make_notif(me, title='read-one', is_read=True)
        self.make_notif(me, title='archived-one', is_archived=True)
        self.make_notif(me, title='fresh-unread')
        c = APIClient()
        c.force_authenticate(user=me)

        titles = lambda body: sorted(i['title'] for i in body['data'])
        self.assertEqual(titles(c.get(LIST_URL).json()),
                         ['fresh-unread', 'read-one'])
        self.assertEqual(titles(c.get(LIST_URL, {'unread': '1'}).json()),
                         ['fresh-unread'])
        self.assertEqual(titles(c.get(LIST_URL, {'include_archived': '1'}).json()),
                         ['archived-one', 'fresh-unread', 'read-one'])


class InboxActionsTest(NotifMixin, TestCase):
    def _client(self, user):
        c = APIClient()
        c.force_authenticate(user=user)
        return c

    def test_mark_read_single(self):
        me = self.make_user('mr')
        _, r = self.make_notif(me)
        resp = self._client(me).post(
            f'{LIST_URL}{r.id}/mark_read/', {}, format='json')
        self.assertEqual(resp.status_code, 200)
        r.refresh_from_db()
        self.assertTrue(r.is_read)
        self.assertIsNotNone(r.read_at)

    def test_mark_read_others_inbox_404(self):
        me = self.make_user('mr404me')
        other = self.make_user('mr404other')
        _, r = self.make_notif(other)
        resp = self._client(me).post(
            f'{LIST_URL}{r.id}/mark_read/', {}, format='json')
        self.assertEqual(resp.status_code, 404)
        r.refresh_from_db()
        self.assertFalse(r.is_read)

    def test_mark_all_read_scoped_to_user(self):
        me = self.make_user('mar')
        other = self.make_user('marother')
        _, mine = self.make_notif(me)
        _, theirs = self.make_notif(other)
        resp = self._client(me).post(f'{LIST_URL}mark_all_read/', {}, format='json')
        self.assertEqual(resp.status_code, 200)
        mine.refresh_from_db()
        theirs.refresh_from_db()
        self.assertTrue(mine.is_read)
        self.assertFalse(theirs.is_read)

    def test_archive_hides_from_default_list(self):
        me = self.make_user('arch')
        _, r = self.make_notif(me)
        c = self._client(me)
        resp = c.post(f'{LIST_URL}{r.id}/archive/', {}, format='json')
        self.assertEqual(resp.status_code, 200)
        r.refresh_from_db()
        self.assertTrue(r.is_archived)
        self.assertEqual(len(c.get(LIST_URL).json()['data']), 0)

    def test_unread_count(self):
        me = self.make_user('cnt')
        self.make_notif(me)
        self.make_notif(me)
        self.make_notif(me, is_read=True)
        self.make_notif(me, is_archived=True)
        body = self._client(me).get(f'{LIST_URL}unread_count/').json()
        self.assertEqual(body['data']['count'], 2)

    def test_write_http_methods_not_allowed(self):
        me = self.make_user('methods')
        _, r = self.make_notif(me)
        c = self._client(me)
        self.assertEqual(c.delete(f'{LIST_URL}{r.id}/').status_code, 405)
        self.assertEqual(c.put(f'{LIST_URL}{r.id}/', {}).status_code, 405)
