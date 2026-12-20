from django.urls import path
from . import views

app_name = 'salons'

urlpatterns = [
    path('', views.salon_home, name='home'),
    path('list/', views.salon_list, name='list'),
    path('detail/<int:salon_id>/', views.salon_detail, name='detail'),
    path('booking/<int:salon_id>/', views.booking_create, name='booking_create'),
    path('my-bookings/', views.booking_list, name='booking_list'),
    path('booking/<int:booking_id>/confirm/', views.booking_confirm, name='booking_confirm'),
    path('booking/<int:booking_id>/cancel/', views.booking_cancel, name='booking_cancel'),
    path('booking/<int:booking_id>/reschedule/', views.booking_reschedule, name='booking_reschedule'),
    path('booking/statistics/', views.booking_statistics, name='booking_statistics'),
    path('super-admin/', views.super_admin, name='super_admin'),
    path('super-admin/create-salon/', views.create_salon, name='create_salon'),
    path('super-admin/create-salon-account/', views.create_salon_account, name='create_salon_account'),
    path('super-admin/<int:salon_id>/approve/', views.approve_salon, name='approve_salon'),
    path('super-admin/<int:salon_id>/reject/', views.reject_salon, name='reject_salon'),
    path('super-admin/<int:salon_id>/suspend/', views.suspend_salon, name='suspend_salon'),
    path('super-admin/<int:salon_id>/activate/', views.activate_salon, name='activate_salon'),
]
