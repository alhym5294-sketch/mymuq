"""
Minimal URL configuration for dalal project
Only essential routes are included to avoid import issues
"""
from django.urls import path
from . import views

urlpatterns = [
    # Home and Basic Pages
    path('', views.home, name='home'),
    path('about/', views.about_page, name='about'),
    path('contact/', views.contact_page, name='contact'),
    path('contact/send/', views.contact_page, name='send_message'),
    path('settings/', views.settings_page, name='settings'),
    path('explore/', views.explore, name='explore'),
    path('map/', views.interactive_map_view, name='interactive_map'),
    path('dashboard/', views.dashboard, name='dashboard'),

    # Authentication
    # path('login/', views.login_page, name='login'),  # Using Django built-in
    # path('logout/', views.logout_page, name='logout'),  # Using Django built-in

    # Properties
    path('property/<str:slug>/', views.property_detail, name='property_detail'),
    path('property/id/<int:property_id>/', views.property_detail_legacy, name='property_detail_legacy'),

    # Categories
    path('category/inside-iraq/', views.category_inside_iraq, name='category_inside_iraq'),
    path('category/hotels/', views.category_hotels, name='category_hotels'),
    path('category/hotels-outside/', views.category_hotels_outside, name='category_hotels_outside'),
    path('category/resorts/', views.category_resorts, name='category_resorts'),
    path('category/outside-iraq/', views.category_outside_iraq, name='category_outside_iraq'),
    path('category/resorts-inside-iraq/', views.category_resorts, name='resorts_inside_iraq'),
    path('category/resorts-outside-iraq/', views.category_resorts, name='resorts_outside_iraq'),

    # Travel
    path('travel-companies/', views.travel_companies, name='travel_companies'),
    path('travel-packages/', views.travel_packages, name='travel_packages'),

    # Jobs
    path('jobs/', views.jobs, name='jobs_list'),
    path('jobs/overview/', views.jobs, name='jobs'),
    path('jobs/post/', views.job_post, name='job_post'),
    path('jobs/<str:slug>/apply/', views.job_apply, name='job_apply'),
    path('jobs/<str:slug>/', views.job_detail_slug, name='job_detail_slug'),

    # Brokers
    path('broker-channels/', views.channels_list_legacy, name='channel_list_legacy'),
    path('broker-channels/', views.channels_list, name='channels_list'),
    path('broker-channel/<slug:slug>/', views.channel_detail_view, name='channel_detail_legacy'),
    path('broker-channel/<int:channel_id>/detail/', views.broker_channel_detail, name='broker_channel_detail'),
    path('brokers/search/', views.channels_list, name='public_broker_search'),
    path('join-broker/', views.contact_page, name='broker_join'),
    path('broker-conversations/', views.user_messages, name='broker_conversation_list'),
    path('appointments/book/', views.contact_page, name='appointment_booking_landing'),

    # Admin
    path('admin-panel/', views.admin_panel, name='admin_panel'),
    path('admin-panel/users/', views.admin_users_list, name='admin_users_list'),
    path('admin-panel/properties/', views.admin_properties_list, name='admin_properties_list'),

    # Chat
    path('chat/', views.chat_view, name='chat'),

    # Messages
    path('messages/', views.user_messages, name='conversations_list'),
    path('messages/<uuid:conversation_id>/', views.conversation_detail, name='conversation_detail'),
    path('messages/start/<int:user_id>/', views.start_conversation, name='start_conversation'),

    # Services
    path('services/', views.public_service_advertisements, name='public_service_advertisements'),

    # Reports
    path('report/', views.submit_report, name='submit_report'),

    # AI Features (Minimal)
    path('smart-assistant/', views.smart_assistant, name='smart_assistant'),
]
