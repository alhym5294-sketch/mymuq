from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase

from flma_movies.models import Genre, Movie, WatchRoom, RoomParticipant, Comment

User = get_user_model()


class PublicApiTests(TestCase):
    def test_movie_list_open_to_anonymous(self):
        genre = Genre.objects.create(name='Drama', name_ar='ط¯ط±ط§ظ…ط§')
        movie = Movie.objects.create(
            title='API Movie', title_ar='ظپظٹظ„ظ…', slug='api-movie',
            description='d', description_ar='ظˆ', release_year=2022, duration=100,
        )
        movie.genres.add(genre)
        response = self.client.get('/flma/api/movies/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'API Movie')

    def test_favorites_requires_auth(self):
        response = self.client.get('/flma/api/favorites/')
        self.assertIn(response.status_code, (401, 403))


class AuthApiTests(TestCase):
    def test_register_returns_tokens(self):
        response = self.client.post('/flma/api/auth/', {
            'action': 'register',
            'username': 'mobileuser',
            'email': 'm@example.com',
            'password': 'Str0ngPass!2026',
        }, content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertIn('access', data)
        self.assertIn('refresh', data)

    def test_login_wrong_password_401(self):
        response = self.client.post('/flma/api/auth/', {
            'action': 'login',
            'username': 'mobileuser',
            'password': 'nope',
        }, content_type='application/json')
        self.assertEqual(response.status_code, 401)


class CommentOwnershipTests(APITestCase):
    """ط­ظ…ط§ظٹط© ط§ظ„ظ…ظ„ظƒظٹط©: ظ„ط§ ظٹط¹ط¯ظ‘ظ„ ظˆظ„ط§ ظٹط­ط°ظپ ط£ط­ط¯ظŒ طھط¹ظ„ظٹظ‚ ط؛ظٹط±ظ‡ ط¹ط¨ط± /api/comments/{id}/ (ظ…ظ†ط¹ IDOR)."""

    def setUp(self):
        self.owner = User.objects.create_user('owner', 'o@example.com', 'Str0ng-Pass!2026')
        self.other = User.objects.create_user('other', 'p@example.com', 'Str0ng-Pass!2026')
        self.movie = Movie.objects.create(
            title='M', title_ar='ظپ', slug='m', description='d',
            description_ar='ط¯', release_year=2020, duration=90, cast='c')
        self.comment = Comment.objects.create(user=self.owner, movie=self.movie, text='hello')

    def test_non_owner_cannot_delete(self):
        self.client.force_authenticate(self.other)
        resp = self.client.delete(f'/flma/api/comments/{self.comment.id}/')
        self.assertEqual(resp.status_code, 403)

    def test_non_owner_cannot_edit(self):
        self.client.force_authenticate(self.other)
        resp = self.client.patch(f'/flma/api/comments/{self.comment.id}/',
                                 {'text': 'hacked'}, format='json')
        self.assertEqual(resp.status_code, 403)

    def test_owner_can_delete(self):
        self.client.force_authenticate(self.owner)
        resp = self.client.delete(f'/flma/api/comments/{self.comment.id}/')
        self.assertEqual(resp.status_code, 204)


class WatchRoomTests(APITestCase):
    """ظ…ظٹط²ط© ط§ظ„ظ…ط´ط§ظ‡ط¯ط© ط§ظ„ط¬ظ…ط§ط¹ظٹط© ط¹ط¨ط± /api/watch-rooms/."""

    def setUp(self):
        self.host = User.objects.create_user('host', 'h@example.com', 'Str0ng-Pass!2026')
        self.guest = User.objects.create_user('guest', 'g@example.com', 'Str0ng-Pass!2026')
        self.movie = Movie.objects.create(
            title='Room Movie', title_ar='ظپ', slug='room-movie', description='d',
            description_ar='ط¯', release_year=2021, duration=110, cast='c')

    def _room(self, user):
        self.client.force_authenticate(user)
        return self.client.post('/flma/api/watch-rooms/', {'movie': self.movie.id}, format='json')

    def test_create_assigns_host_and_unique_code_and_autojoins(self):
        resp = self._room(self.host)
        self.assertEqual(resp.status_code, 201)
        room = WatchRoom.objects.get(id=resp.data['id'])
        self.assertEqual(room.host, self.host)
        self.assertEqual(len(room.room_code), 6)
        self.assertTrue(RoomParticipant.objects.filter(room=room, user=self.host).exists())

    def test_create_requires_content(self):
        self.client.force_authenticate(self.host)
        resp = self.client.post('/flma/api/watch-rooms/', {}, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_anonymous_cannot_create(self):
        resp = self.client.post('/flma/api/watch-rooms/', {'movie': self.movie.id}, format='json')
        self.assertIn(resp.status_code, (401, 403))

    def test_join_by_code(self):
        room = self._room(self.host).data
        self.client.force_authenticate(self.guest)
        resp = self.client.post('/flma/api/watch-rooms/join/',
                                {'room_code': room['room_code']}, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(RoomParticipant.objects.filter(room_id=room['id'], user=self.guest).exists())

    def test_join_bad_code_404(self):
        self.client.force_authenticate(self.guest)
        resp = self.client.post('/flma/api/watch-rooms/join/',
                                {'room_code': 'ZZZZZZ'}, format='json')
        self.assertEqual(resp.status_code, 404)

    def test_sync_only_host(self):
        room = self._room(self.host).data
        rid = room['id']
        self.client.force_authenticate(self.guest)
        denied = self.client.post(f'/flma/api/watch-rooms/{rid}/sync/',
                                  {'current_time': 42}, format='json')
        self.assertIn(denied.status_code, (403, 404))
        self.client.force_authenticate(self.host)
        ok = self.client.post(f'/flma/api/watch-rooms/{rid}/sync/',
                              {'current_time': 42, 'is_playing': True}, format='json')
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.data['current_time'], 42.0)
        self.assertTrue(ok.data['is_playing'])

    def test_sync_rejects_non_numeric_time(self):
        room = self._room(self.host).data
        self.client.force_authenticate(self.host)
        resp = self.client.post(f"/flma/api/watch-rooms/{room['id']}/sync/",
                               {'current_time': 'abc'}, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_state_requires_membership(self):
        room = self._room(self.host).data
        stranger = User.objects.create_user('stranger', 's@example.com', 'Str0ng-Pass!2026')
        self.client.force_authenticate(stranger)
        resp = self.client.get(f"/flma/api/watch-rooms/{room['id']}/state/")
        self.assertIn(resp.status_code, (403, 404))

    def test_close_removes_from_active_list(self):
        room = self._room(self.host).data
        self.client.force_authenticate(self.host)
        resp = self.client.post(f"/flma/api/watch-rooms/{room['id']}/close/", {}, format='json')
        self.assertEqual(resp.status_code, 200)
        listed = self.client.get('/flma/api/watch-rooms/')
        ids = [r['id'] for r in listed.data.get('results', listed.data)] \
            if isinstance(listed.data, dict) else [r['id'] for r in listed.data]
        self.assertNotIn(room['id'], ids)


