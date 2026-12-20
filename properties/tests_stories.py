"""
Tests for properties/stories.py — story creation, 24h feed window,
view tracking, viewers list permissions.
"""
import shutil
import tempfile
import uuid
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone

from .models import Broker, BrokerChannel, ChannelContent, StoryView

FEED_URL = '/api/stories/feed/'
CREATE_URL = '/api/stories/create/'


def _unique():
    return uuid.uuid4().hex[:8]


class StoryMixin:
    def setUp(self):
        self._media_dir = tempfile.mkdtemp()
        self._media_override = override_settings(MEDIA_ROOT=self._media_dir)
        self._media_override.enable()
        cache.clear()

        self.broker_user = User.objects.create_user(
            username=f'st_brk_{_unique()}', password='x')
        self.viewer_user = User.objects.create_user(
            username=f'st_vwr_{_unique()}', password='x')
        self.broker = Broker.objects.create(
            user=self.broker_user, role='main', office_name='sn',
            phone=f'3{_unique()}')
        self.channel = BrokerChannel.objects.get(broker=self.broker)
        self.channel.status = BrokerChannel.STATUS_ACTIVE
        self.channel.save(update_fields=['status'])

    def tearDown(self):
        self._media_override.disable()
        shutil.rmtree(self._media_dir, ignore_errors=True)
        super().tearDown()

    def login(self, user):
        self.assertTrue(self.client.login(username=user.username, password='x'))

    def make_story(self, channel=None, minutes_ago=10, text='قصة نصية'):
        now = timezone.now()
        return ChannelContent.objects.create(
            channel=channel or self.channel,
            content_type='story',
            title='قصة',
            content=text,
            status='published',
            published_at=now - timedelta(minutes=minutes_ago),
            expires_at=now - timedelta(minutes=minutes_ago) + timedelta(hours=24),
        )


class StoryFeedTests(StoryMixin, TestCase):
    def test_feed_lists_live_stories_only(self):
        live = self.make_story()
        self.make_story(minutes_ago=25 * 60)  # expired
        post = ChannelContent.objects.create(
            channel=self.channel, content_type='post', title='منشور',
            content='x', status='published', published_at=timezone.now())
        resp = self.client.get(FEED_URL)
        self.assertEqual(resp.status_code, 200)
        ids = [r['id'] for r in resp.json()['results']]
        self.assertIn(live.id, ids)
        self.assertNotIn(post.id, ids)
        self.assertEqual(len(ids), 1)

    def test_feed_excludes_inactive_channels(self):
        self.channel.status = BrokerChannel.STATUS_SUSPENDED
        self.channel.save(update_fields=['status'])
        self.make_story()
        resp = self.client.get(FEED_URL)
        self.assertEqual(resp.json()['results'], [])

    def test_feed_marks_viewed_for_authenticated_user(self):
        story = self.make_story()
        StoryView.objects.create(story=story, user=self.viewer_user)
        self.login(self.viewer_user)
        resp = self.client.get(FEED_URL)
        result = resp.json()['results'][0]
        self.assertTrue(result['is_viewed'])
        self.assertFalse(result['is_mine'])

    def test_feed_flags_own_story(self):
        self.make_story()
        self.login(self.broker_user)
        resp = self.client.get(FEED_URL)
        self.assertTrue(resp.json()['results'][0]['is_mine'])


class StoryCreateTests(StoryMixin, TestCase):
    def test_create_requires_auth(self):
        resp = self.client.post(CREATE_URL, {'content': 'نص'})
        self.assertIn(resp.status_code, (401, 403))

    def test_create_text_story_sets_24h_expiry(self):
        self.login(self.broker_user)
        resp = self.client.post(CREATE_URL, {'content': 'إعلان عاجل'},
                                content_type='multipart/form-data')
        self.assertEqual(resp.status_code, 201)
        story = ChannelContent.objects.get(pk=resp.json()['story']['id'])
        self.assertEqual(story.content_type, 'story')
        self.assertEqual(story.channel, self.channel)
        delta = story.expires_at - story.published_at
        self.assertEqual(delta, timedelta(hours=24))

    def test_create_rejects_empty_story(self):
        self.login(self.broker_user)
        resp = self.client.post(CREATE_URL, {'content': '   '},
                                content_type='multipart/form-data')
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()['error_code'], 'empty_story')

    def test_create_without_channel_forbidden(self):
        outsider = User.objects.create_user(username=f'st_out_{_unique()}',
                                            password='x')
        self.login(outsider)
        resp = self.client.post(CREATE_URL, {'content': 'نص'},
                                content_type='multipart/form-data')
        self.assertEqual(resp.status_code, 403)


class StoryViewTrackingTests(StoryMixin, TestCase):
    def test_view_increments_once_per_user(self):
        story = self.make_story()
        self.login(self.viewer_user)
        url = f'/api/stories/{story.id}/view/'
        resp1 = self.client.post(url)
        self.assertTrue(resp1.json()['success'])
        self.assertEqual(ChannelContent.objects.get(pk=story.id).views_count, 1)

        resp2 = self.client.post(url)
        self.assertTrue(resp2.json().get('already_viewed'))
        self.assertEqual(ChannelContent.objects.get(pk=story.id).views_count, 1)
        self.assertEqual(StoryView.objects.filter(story=story).count(), 1)

    def test_view_of_expired_story_404(self):
        story = self.make_story(minutes_ago=25 * 60)
        self.login(self.viewer_user)
        resp = self.client.post(f'/api/stories/{story.id}/view/')
        self.assertEqual(resp.status_code, 404)

    def test_viewers_list_owner_only(self):
        story = self.make_story()
        StoryView.objects.create(story=story, user=self.viewer_user)
        url = f'/api/stories/{story.id}/viewers/'

        self.login(self.viewer_user)
        self.assertEqual(self.client.get(url).status_code, 403)

        self.login(self.broker_user)
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        viewers = resp.json()['viewers']
        self.assertEqual(len(viewers), 1)
        self.assertEqual(viewers[0]['username'], self.viewer_user.username)
