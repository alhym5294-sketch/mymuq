from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    AuthView, UserProfileView, GenreViewSet, MovieViewSet,
    SeriesViewSet, SeasonViewSet, EpisodeViewSet, FavoriteViewSet,
    WatchHistoryViewSet, NotificationViewSet, CommentViewSet,
    SearchView, HomeView, WatchRoomViewSet
)

router = DefaultRouter()
router.register(r'genres', GenreViewSet)
router.register(r'movies', MovieViewSet)
router.register(r'series', SeriesViewSet)
router.register(r'seasons', SeasonViewSet)
router.register(r'episodes', EpisodeViewSet)
router.register(r'favorites', FavoriteViewSet, basename='favorite')
router.register(r'watch-history', WatchHistoryViewSet, basename='watch-history')
router.register(r'notifications', NotificationViewSet, basename='notification')
router.register(r'comments', CommentViewSet, basename='comment')
router.register(r'watch-rooms', WatchRoomViewSet, basename='watch-room')

urlpatterns = [
    path('auth/', AuthView.as_view(), name='auth'),
    path('profile/', UserProfileView.as_view(), name='profile'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('search/', SearchView.as_view(), name='search'),
    path('home/', HomeView.as_view(), name='home'),
    path('', include(router.urls)),
]
