from django.urls import path
from . import views

app_name = 'cinema'

urlpatterns = [
    path('', views.cinema_home, name='home'),
    path('movie/<int:movie_id>/', views.movie_detail, name='movie_detail'),
    path('movie/<int:movie_id>/review/', views.movie_review, name='movie_review'),
    path('movie/<int:movie_id>/interest/', views.coming_soon_interest, name='coming_soon_interest'),
    path('book/<int:showtime_id>/', views.book_showtime, name='book_showtime'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('booking/<int:booking_id>/cancel/', views.cancel_booking, name='cancel_booking'),
    path('booking/<int:booking_id>/ticket/', views.booking_ticket, name='booking_ticket'),
    path('super-admin/', views.cinema_super_admin, name='super_admin'),
]
