from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
import secrets
import string
from flma_movies.models import (
    Movie, Series, Season, Episode, Genre,
    Review, Favorite, WatchHistory, Notification,
    Comment, CommentLike, WatchRoom, RoomParticipant
)
from .serializers import (
    UserSerializer, GenreSerializer, MovieListSerializer,
    MovieDetailSerializer, SeriesListSerializer, SeriesDetailSerializer,
    SeasonSerializer, EpisodeSerializer, ReviewSerializer,
    FavoriteSerializer, WatchHistorySerializer, NotificationSerializer,
    CommentSerializer, LoginSerializer, RegisterSerializer,
    WatchRoomSerializer, RoomParticipantSerializer
)

User = get_user_model()


class AuthView(APIView):
    """ط¹ط±ط¶ ظ„ظ„ظ…طµط§ط¯ظ‚ط© (طھط³ط¬ظٹظ„ ط§ظ„ط¯ط®ظˆظ„ ظˆط§ظ„طھط³ط¬ظٹظ„)"""
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    def post(self, request, *args, **kwargs):
        action_type = request.data.get('action')

        if action_type == 'login':
            return self.login(request)
        elif action_type == 'register':
            return self.register(request)
        else:
            return Response(
                {'error': 'ظٹط¬ط¨ طھط­ط¯ظٹط¯ action: login ط£ظˆ register'},
                status=status.HTTP_400_BAD_REQUEST
            )

    def login(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            username = serializer.validated_data['username']
            password = serializer.validated_data['password']

            user = authenticate(username=username, password=password)
            if user:
                refresh = RefreshToken.for_user(user)
                return Response({
                    'access': str(refresh.access_token),
                    'refresh': str(refresh),
                    'user': UserSerializer(user).data
                })
            else:
                return Response(
                    {'error': 'ط§ط³ظ… ط§ظ„ظ…ط³طھط®ط¯ظ… ط£ظˆ ظƒظ„ظ…ط© ط§ظ„ظ…ط±ظˆط± ط؛ظٹط± طµط­ظٹط­ط©'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def register(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = User(
                username=serializer.validated_data['username'],
                email=serializer.validated_data['email'],
                first_name=serializer.validated_data.get('first_name', ''),
                last_name=serializer.validated_data.get('last_name', '')
            )
            try:
                validate_password(serializer.validated_data['password'], user)
            except DjangoValidationError as e:
                return Response({'password': list(e.messages)},
                                status=status.HTTP_400_BAD_REQUEST)
            user.set_password(serializer.validated_data['password'])
            user.save()
            refresh = RefreshToken.for_user(user)
            return Response({
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': UserSerializer(user).data
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserProfileView(APIView):
    """ط¹ط±ط¶ ظ„ظ…ظ„ظپ ط§ظ„ظ…ط³طھط®ط¯ظ…"""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

    def put(self, request):
        serializer = UserSerializer(
            request.user,
            data=request.data,
            partial=True
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class GenreViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet ظ„ظ„طھطµظ†ظٹظپط§طھ"""
    queryset = Genre.objects.all()
    serializer_class = GenreSerializer
    permission_classes = [permissions.AllowAny]


class MovieViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet ظ„ظ„ط£ظپظ„ط§ظ…"""
    queryset = Movie.objects.all()
    permission_classes = [permissions.AllowAny]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return MovieDetailSerializer
        return MovieListSerializer

    def get_queryset(self):
        queryset = Movie.objects.all().prefetch_related('genres')
        genre_id = self.request.query_params.get('genre')
        year = self.request.query_params.get('year')
        search = self.request.query_params.get('search')
        featured = self.request.query_params.get('featured')

        if genre_id:
            queryset = queryset.filter(genres__id=genre_id)
        if year:
            queryset = queryset.filter(release_year=year)
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(title_ar__icontains=search)
            )
        if featured:
            queryset = queryset.filter(is_featured=True)

        return queryset.distinct()

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def favorite(self, request, pk=None):
        """ط¥ط¶ط§ظپط©/ط¥ط²ط§ظ„ط© ظ…ظ† ط§ظ„ظ…ظپط¶ظ„ط©"""
        movie = self.get_object()
        favorite, created = Favorite.objects.get_or_create(
            user=request.user,
            movie=movie
        )
        if not created:
            favorite.delete()
            return Response({'status': 'removed'})
        return Response({'status': 'added'})

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def rate(self, request, pk=None):
        """طھظ‚ظٹظٹظ… ط§ظ„ظپظٹظ„ظ…"""
        movie = self.get_object()
        try:
            rating = int(request.data.get('rating'))
        except (TypeError, ValueError):
            rating = None
        if rating is None or not 1 <= rating <= 10:
            return Response(
                {'error': 'ط§ظ„طھظ‚ظٹظٹظ… ظٹط¬ط¨ ط£ظ† ظٹظƒظˆظ† ط±ظ‚ظ…ط§ظ‹ ط¨ظٹظ† 1 ظˆ 10'},
                status=status.HTTP_400_BAD_REQUEST
            )

        review, created = Review.objects.update_or_create(
            user=request.user,
            movie=movie,
            defaults={'rating': rating, 'comment': request.data.get('comment', '')}
        )
        serializer = ReviewSerializer(review)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def update_progress(self, request, pk=None):
        """طھط­ط¯ظٹط« طھظ‚ط¯ظ… ط§ظ„ظ…ط´ط§ظ‡ط¯ط©"""
        movie = self.get_object()
        try:
            progress = max(0, min(100, int(float(request.data.get('progress', 0)))))
            current_time = max(0.0, float(request.data.get('current_time', 0)))
        except (TypeError, ValueError):
            return Response(
                {'error': 'ظ‚ظٹظ… ط؛ظٹط± طµط§ظ„ط­ط© ظ„ظ„طھظ‚ط¯ظ…'},
                status=status.HTTP_400_BAD_REQUEST
            )

        history, created = WatchHistory.objects.update_or_create(
            user=request.user,
            movie=movie,
            defaults={
                'progress': progress,
                'current_time': current_time,
                'completed': progress >= 90
            }
        )
        return Response({'status': 'updated'})


class SeriesViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet ظ„ظ„ظ…ط³ظ„ط³ظ„ط§طھ"""
    queryset = Series.objects.all()
    permission_classes = [permissions.AllowAny]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return SeriesDetailSerializer
        return SeriesListSerializer

    def get_queryset(self):
        queryset = Series.objects.all().prefetch_related('genres')
        genre_id = self.request.query_params.get('genre')
        year = self.request.query_params.get('year')
        search = self.request.query_params.get('search')
        featured = self.request.query_params.get('featured')

        if genre_id:
            queryset = queryset.filter(genres__id=genre_id)
        if year:
            queryset = queryset.filter(release_year=year)
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(title_ar__icontains=search)
            )
        if featured:
            queryset = queryset.filter(is_featured=True)

        return queryset.distinct()

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def favorite(self, request, pk=None):
        """ط¥ط¶ط§ظپط©/ط¥ط²ط§ظ„ط© ظ…ظ† ط§ظ„ظ…ظپط¶ظ„ط©"""
        series = self.get_object()
        favorite, created = Favorite.objects.get_or_create(
            user=request.user,
            series=series
        )
        if not created:
            favorite.delete()
            return Response({'status': 'removed'})
        return Response({'status': 'added'})

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def rate(self, request, pk=None):
        """طھظ‚ظٹظٹظ… ط§ظ„ظ…ط³ظ„ط³ظ„"""
        series = self.get_object()
        try:
            rating = int(request.data.get('rating'))
        except (TypeError, ValueError):
            rating = None
        if rating is None or not 1 <= rating <= 10:
            return Response(
                {'error': 'ط§ظ„طھظ‚ظٹظٹظ… ظٹط¬ط¨ ط£ظ† ظٹظƒظˆظ† ط±ظ‚ظ…ط§ظ‹ ط¨ظٹظ† 1 ظˆ 10'},
                status=status.HTTP_400_BAD_REQUEST
            )

        review, created = Review.objects.update_or_create(
            user=request.user,
            series=series,
            defaults={'rating': rating, 'comment': request.data.get('comment', '')}
        )
        serializer = ReviewSerializer(review)
        return Response(serializer.data)


class SeasonViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet ظ„ظ„ظ…ظˆط§ط³ظ…"""
    queryset = Season.objects.all()
    serializer_class = SeasonSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        series_id = self.request.query_params.get('series')
        if series_id:
            return Season.objects.filter(series_id=series_id)
        return Season.objects.all()


class EpisodeViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet ظ„ظ„ط­ظ„ظ‚ط§طھ"""
    queryset = Episode.objects.all()
    serializer_class = EpisodeSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        season_id = self.request.query_params.get('season')
        if season_id:
            return Episode.objects.filter(season_id=season_id)
        return Episode.objects.all()

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def update_progress(self, request, pk=None):
        """طھط­ط¯ظٹط« طھظ‚ط¯ظ… ط§ظ„ظ…ط´ط§ظ‡ط¯ط©"""
        episode = self.get_object()
        try:
            progress = max(0, min(100, int(float(request.data.get('progress', 0)))))
            current_time = max(0.0, float(request.data.get('current_time', 0)))
        except (TypeError, ValueError):
            return Response(
                {'error': 'ظ‚ظٹظ… ط؛ظٹط± طµط§ظ„ط­ط© ظ„ظ„طھظ‚ط¯ظ…'},
                status=status.HTTP_400_BAD_REQUEST
            )

        history, created = WatchHistory.objects.update_or_create(
            user=request.user,
            episode=episode,
            series=episode.series,
            defaults={
                'progress': progress,
                'current_time': current_time,
                'completed': progress >= 90
            }
        )
        return Response({'status': 'updated'})


class FavoriteViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet ظ„ظ„ظ…ظپط¶ظ„ط©"""
    serializer_class = FavoriteSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Favorite.objects.filter(user=self.request.user).order_by('-added_at')


class WatchHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet ظ„ط³ط¬ظ„ ط§ظ„ظ…ط´ط§ظ‡ط¯ط©"""
    serializer_class = WatchHistorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return WatchHistory.objects.filter(user=self.request.user).order_by('-watched_at')


class NotificationViewSet(viewsets.ModelViewSet):
    """ViewSet ظ„ظ„ط¥ط´ط¹ط§ط±ط§طھ"""
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user).order_by('-created_at')

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """طھط­ط¯ظٹط¯ ط¬ظ…ظٹط¹ ط§ظ„ط¥ط´ط¹ط§ط±ط§طھ ظƒظ…ظ‚ط±ظˆط،ط©"""
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({'status': 'all marked as read'})


class CommentViewSet(viewsets.ModelViewSet):
    """ViewSet ظ„ظ„طھط¹ظ„ظٹظ‚ط§طھ"""
    serializer_class = CommentSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        movie_id = self.request.query_params.get('movie')
        series_id = self.request.query_params.get('series')
        episode_id = self.request.query_params.get('episode')

        queryset = Comment.objects.filter(parent=None).prefetch_related(
            'user', 'likes', 'replies__user', 'replies__likes'
        )
        if movie_id:
            queryset = queryset.filter(movie_id=movie_id)
        if series_id:
            queryset = queryset.filter(series_id=series_id)
        if episode_id:
            queryset = queryset.filter(episode_id=episode_id)

        return queryset.order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def _ensure_owner(self, obj):
        """ط§ظ„ط³ظ…ط§ط­ ظ„طµط§ط­ط¨ ط§ظ„طھط¹ظ„ظٹظ‚ ط£ظˆ ط§ظ„ظ…ط´ط±ظپ ظپظ‚ط· ط¨ط§ظ„طھط¹ط¯ظٹظ„ ظˆط§ظ„ط­ط°ظپ â€” ظٹظ…ظ†ط¹ IDOR ط¹ظ„ظ‰ /api/comments/{id}/."""
        if not (obj.user_id == self.request.user.id or self.request.user.is_staff):
            raise PermissionDenied('ظ„ط§ ظٹظ…ظƒظ†ظƒ طھط¹ط¯ظٹظ„ ط£ظˆ ط­ط°ظپ طھط¹ظ„ظٹظ‚ ط؛ظٹط±ظƒ.')

    def update(self, request, *args, **kwargs):
        self._ensure_owner(self.get_object())
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        self._ensure_owner(self.get_object())
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def like(self, request, pk=None):
        """ط¥ط¹ط¬ط§ط¨ ط¨طھط¹ظ„ظٹظ‚"""
        comment = self.get_object()
        like, created = CommentLike.objects.get_or_create(
            user=request.user,
            comment=comment
        )
        if not created:
            like.delete()
            return Response({'status': 'unliked'})
        return Response({'status': 'liked'})


def _generate_room_code():
    """طھظˆظ„ظٹط¯ ظƒظˆط¯ ط؛ط±ظپط© ظپط±ظٹط¯ ظ…ظ† 6 ط£ط­ط±ظپ/ط£ط±ظ‚ط§ظ…."""
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = ''.join(secrets.choice(alphabet) for _ in range(6))
        if not WatchRoom.objects.filter(room_code=code).exists():
            return code


class WatchRoomViewSet(viewsets.ModelViewSet):
    """ط؛ط±ظپ ط§ظ„ظ…ط´ط§ظ‡ط¯ط© ط§ظ„ط¬ظ…ط§ط¹ظٹط© (watch parties) â€” ط¥ظ†ط´ط§ط،/ط§ظ†ط¶ظ…ط§ظ…/ظ…ط²ط§ظ…ظ†ط© طھط´ط؛ظٹظ„."""
    serializer_class = WatchRoomSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    def get_queryset(self):
        return WatchRoom.objects.filter(is_active=True).prefetch_related(
            'participants__user', 'host'
        ).order_by('-created_at')

    def _ensure_member_or_host(self, room):
        if not (room.host_id == self.request.user.id
                or RoomParticipant.objects.filter(room=room, user=self.request.user).exists()):
            raise PermissionDenied('ظٹط¬ط¨ ط£ظ† طھظƒظˆظ† ط¶ظ…ظ† ط§ظ„ط؛ط±ظپط© ظ„ظ„ظˆطµظˆظ„ ط¥ظ„ظٹظ‡ط§.')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = _generate_room_code()
        room = serializer.save(host=request.user, room_code=code)
        # ط§ظ„ظ…ط¶ظٹظپ ظ…ط´ط§ط±ظƒ طھظ„ظ‚ط§ط¦ظٹط§ظ‹
        RoomParticipant.objects.get_or_create(room=room, user=request.user)
        return Response(
            self.get_serializer(room, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, *args, **kwargs):
        room = self.get_object()
        self._ensure_member_or_host(room)
        return Response(self.get_serializer(room, context={'request': request}).data)

    @action(detail=False, methods=['post'])
    def join(self, request):
        """ط§ظ„ط§ظ†ط¶ظ…ط§ظ… ط¥ظ„ظ‰ ط؛ط±ظپط© ط¹ط¨ط± ط±ظ…ط²ظ‡ط§."""
        code = (request.data.get('room_code') or '').strip().upper()
        if not code:
            return Response({'detail': 'ط±ظ…ط² ط§ظ„ط؛ط±ظپط© ظ…ط·ظ„ظˆط¨.'}, status=status.HTTP_400_BAD_REQUEST)
        room = WatchRoom.objects.filter(room_code=code, is_active=True).first()
        if room is None:
            return Response({'detail': 'ط§ظ„ط؛ط±ظپط© ط؛ظٹط± ظ…ظˆط¬ظˆط¯ط© ط£ظˆ ظ…ط؛ظ„ظ‚ط©.'}, status=status.HTTP_404_NOT_FOUND)
        participant, created = RoomParticipant.objects.get_or_create(room=room, user=request.user)
        return Response({
            'status': 'joined' if created else 'already_joined',
            'room': self.get_serializer(room, context={'request': request}).data,
        })

    @action(detail=True, methods=['post'])
    def leave(self, request, pk=None):
        room = self.get_object()
        deleted, _ = RoomParticipant.objects.filter(room=room, user=request.user).delete()
        if not deleted:
            return Response({'detail': 'ظ„ط³طھ ط¶ظ…ظ† ظ‡ط°ظ‡ ط§ظ„ط؛ط±ظپط©.'}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'status': 'left'})

    @action(detail=True, methods=['get'])
    def state(self, request, pk=None):
        """ظ†ظ‚ط·ط© ط§ط³طھط·ظ„ط§ط¹ ظ„ط­ط§ظ„ط© ط§ظ„طھط´ط؛ظٹظ„ â€” ظٹطھط³ط§ط¨ظ‚ ط§ظ„ظ…ط´ط§ط±ظƒظˆظ† ط¹ظ„ظٹظ‡ط§ ظ„ظ„ظ…ط²ط§ظ…ظ†ط©."""
        room = self.get_object()
        self._ensure_member_or_host(room)
        return Response({
            'current_time': room.current_time,
            'is_playing': room.is_playing,
            'participant_count': room.participant_count,
        })

    @action(detail=True, methods=['post'])
    def sync(self, request, pk=None):
        """ط§ظ„ظ…ط¶ظٹظپ ظپظ‚ط· ظٹط­ط¯ظ‘ط« ظ…ظˆط¶ط¹ ط§ظ„طھط´ط؛ظٹظ„ ظˆط­ط§ظ„ط© ط§ظ„ظ„ط¹ط¨."""
        room = self.get_object()
        if room.host_id != request.user.id:
            raise PermissionDenied('ط§ظ„ظ…ط¶ظٹظپ ظپظ‚ط· ظٹظ…ظƒظ†ظ‡ ظ…ط²ط§ظ…ظ†ط© ط§ظ„طھط´ط؛ظٹظ„.')
        try:
            current_time = float(request.data.get('current_time', room.current_time))
        except (TypeError, ValueError):
            return Response({'detail': 'current_time ظٹط¬ط¨ ط£ظ† ظٹظƒظˆظ† ط±ظ‚ظ…ط§ظ‹.'}, status=status.HTTP_400_BAD_REQUEST)
        is_playing = request.data.get('is_playing')
        room.current_time = max(0.0, current_time)
        if is_playing is not None:
            room.is_playing = str(is_playing).lower() in ('1', 'true', 'yes', 'on')
        room.save(update_fields=['current_time', 'is_playing'])
        return Response({
            'current_time': room.current_time,
            'is_playing': room.is_playing,
        })

    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):
        """ط§ظ„ظ…ط¶ظٹظپ ظٹط؛ظ„ظ‚ ط§ظ„ط؛ط±ظپط©."""
        room = self.get_object()
        if room.host_id != request.user.id:
            raise PermissionDenied('ط§ظ„ظ…ط¶ظٹظپ ظپظ‚ط· ظٹظ…ظƒظ†ظ‡ ط¥ط؛ظ„ط§ظ‚ ط§ظ„ط؛ط±ظپط©.')
        room.is_active = False
        room.save(update_fields=['is_active'])
        return Response({'status': 'closed'})


class SearchView(APIView):
    """ط¹ط±ط¶ ظ„ظ„ط¨ط­ط« ط§ظ„ظ…طھظ‚ط¯ظ…"""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        query = request.query_params.get('q', '')
        if not query:
            return Response({'movies': [], 'series': []})

        movies = Movie.objects.filter(
            Q(title__icontains=query) |
            Q(title_ar__icontains=query)
        )[:10]

        series = Series.objects.filter(
            Q(title__icontains=query) |
            Q(title_ar__icontains=query)
        )[:10]

        return Response({
            'movies': MovieListSerializer(movies, many=True, context={'request': request}).data,
            'series': SeriesListSerializer(series, many=True, context={'request': request}).data
        })


class HomeView(APIView):
    """ط¹ط±ط¶ ظ„ظ„طµظپط­ط© ط§ظ„ط±ط¦ظٹط³ظٹط©"""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        user = request.user

        # ظ…ط­طھظˆظ‰ ظ…ظ…ظٹط²
        featured_movies = Movie.objects.filter(is_featured=True)[:10]
        featured_series = Series.objects.filter(is_featured=True)[:10]

        # ط£ظپظ„ط§ظ… ظˆظ…ط³ظ„ط³ظ„ط§طھ ط¬ط¯ظٹط¯ط©
        latest_movies = Movie.objects.all()[:10]
        latest_series = Series.objects.all()[:10]

        # ط§ظ„ط£ط¹ظ„ظ‰ طھظ‚ظٹظٹظ…ط§ظ‹
        top_movies = Movie.objects.filter(rating__gte=7).order_by('-rating')[:10]
        top_series = Series.objects.filter(rating__gte=7).order_by('-rating')[:10]

        # ط§ظ„طھظˆطµظٹط§طھ (ظ„ظ„ظ…ط³طھط®ط¯ظ… ط§ظ„ظ…ط³ط¬ظ„)
        recommendations = {'movies': [], 'series': []}
        if user.is_authenticated:
            recommended_movies = Movie.get_recommendations_for_user(user, limit=10)
            recommended_series = Series.get_recommendations_for_user(user, limit=10)
            recommendations = {
                'movies': MovieListSerializer(recommended_movies, many=True, context={'request': request}).data,
                'series': SeriesListSerializer(recommended_series, many=True, context={'request': request}).data
            }

        return Response({
            'featured_movies': MovieListSerializer(featured_movies, many=True, context={'request': request}).data,
            'featured_series': SeriesListSerializer(featured_series, many=True, context={'request': request}).data,
            'latest_movies': MovieListSerializer(latest_movies, many=True, context={'request': request}).data,
            'latest_series': SeriesListSerializer(latest_series, many=True, context={'request': request}).data,
            'top_movies': MovieListSerializer(top_movies, many=True, context={'request': request}).data,
            'top_series': SeriesListSerializer(top_series, many=True, context={'request': request}).data,
            'recommendations': recommendations
        })

