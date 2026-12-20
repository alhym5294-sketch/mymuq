from django.urls import path
from . import views
from . import views_archive
from . import views_messaging
from . import views_instructions
from . import views_announcements

app_name = 'coaches'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('add-trainee/', views.add_trainee, name='add_trainee'),
    path('remove-trainee/<int:trainee_id>/', views.remove_trainee, name='remove_trainee'),
    path('trainee/<int:trainee_id>/', views.trainee_detail, name='trainee_detail'),
    path('trainees/', views.trainee_list, name='trainee_list'),
    path('program/create/', views.create_program, name='create_program'),
    path('program/<int:program_id>/', views.program_detail, name='program_detail'),
    path('program/<int:program_id>/add-exercise/', views.add_exercise, name='add_exercise'),
    path('schedule/', views.schedule, name='schedule'),
    path('schedule/add/', views.add_schedule, name='add_schedule'),
    # الإدارة المالية
    path('finances/', views.finances, name='finances'),
    path('finances/export/', views.finances_export, name='finances_export'),
    path('trainee/<int:trainee_id>/create-subscription/', views.create_subscription, name='create_subscription'),
    path('subscription/<int:subscription_id>/add-payment/', views.add_payment, name='add_payment'),
    path('attendance/', views.trainer_mark_attendance, name='trainer_mark_attendance'),
    path('subscription/<int:subscription_id>/toggle/', views.toggle_subscription, name='toggle_subscription'),
    path('attendance/mark/', views.mark_attendance_trainer, name='mark_attendance_trainer'),
    # نظام الأرشفة
    path('archive/', views_archive.archive_view, name='archive'),
    path('archive/trainee/<int:trainee_id>/', views_archive.archive_trainee, name='archive_trainee'),
    path('archive/detail/<int:archive_id>/', views_archive.archive_detail, name='archive_detail'),
    path('archive/restore/<int:archive_id>/', views_archive.restore_trainee, name='restore_trainee'),
    path('archive/statistics/', views_archive.archive_statistics, name='archive_statistics'),
    
    # نظام المراسلة
    path('messages/', views_messaging.inbox_view, name='inbox'),
    path('messages/sent/', views_messaging.sent_messages_view, name='sent_messages'),
    path('messages/compose/', views_messaging.compose_message_view, name='compose_message'),
    path('messages/<int:message_id>/', views_messaging.message_detail_view, name='message_detail'),
    path('messages/<int:message_id>/delete/', views_messaging.delete_message_view, name='delete_message'),
    path('messages/threads/', views_messaging.threads_view, name='message_threads'),
    path('messages/threads/<int:thread_id>/', views_messaging.thread_detail_view, name='thread_detail'),
    path('messages/threads/<int:thread_id>/send/', views_messaging.send_thread_message_view, name='send_thread_message'),
    path('messages/unread-count/', views_messaging.get_unread_count_view, name='unread_count'),
    path('messages/search/', views_messaging.search_messages_view, name='search_messages'),
    
    # تعليمات المدرب
    path('instructions/', views_instructions.instructions_list, name='instructions_list'),
    path('instructions/add/', views_instructions.add_instruction, name='add_instruction'),
    path('instructions/<int:instruction_id>/', views_instructions.instruction_detail, name='instruction_detail'),
    path('instructions/<int:instruction_id>/edit/', views_instructions.edit_instruction, name='edit_instruction'),
    path('instructions/<int:instruction_id>/delete/', views_instructions.delete_instruction, name='delete_instruction'),
    path('instructions/<int:instruction_id>/toggle/', views_instructions.toggle_instruction_status, name='toggle_instruction_status'),
    
    # إعلانات ونشاطات
    path('announcements/', views_announcements.announcements_list, name='announcements_list'),
    path('announcements/add/', views_announcements.add_announcement, name='add_announcement'),
    path('announcements/<int:announcement_id>/', views_announcements.announcement_detail, name='announcement_detail'),
    path('announcements/<int:announcement_id>/edit/', views_announcements.edit_announcement, name='edit_announcement'),
    path('announcements/<int:announcement_id>/delete/', views_announcements.delete_announcement, name='delete_announcement'),
    path('announcements/<int:announcement_id>/toggle/', views_announcements.toggle_announcement_status, name='toggle_announcement_status'),
    path('announcements/<int:announcement_id>/preview/', views_announcements.preview_announcement_modal, name='preview_announcement_modal'),
]
