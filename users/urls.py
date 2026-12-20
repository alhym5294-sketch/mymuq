from django.urls import path
from . import views
from . import views_trainer
from . import views_attendance
from . import views_subscriptions
from . import views_earnings
from . import views_promo
from . import views_freeze
from . import views_arduino
from . import views_gate
from . import views_dashboard
from . import views_notifications
from . import views_loyalty
from . import views_chat

app_name = 'users'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('trainee-dashboard/', views_dashboard.trainee_dashboard, name='trainee_dashboard'),
    path('app/', views.trainee_app, name='trainee_app'),
    path('profile/', views.profile, name='profile'),
    path('mark-attendance/', views.mark_attendance, name='mark_attendance'),
    path('mark-checkout/', views.mark_checkout, name='mark_checkout'),
    path('attendance/', views.attendance_history, name='attendance_history'),
    path('add-progress/', views.add_progress, name='add_progress'),
    path('progress/', views.progress_history, name='progress_history'),
    path('programs/', views.my_programs, name='my_programs'),
    path('program/<int:program_id>/', views.program_detail, name='program_detail'),
    path('diet-plans/', views.my_diet_plans, name='diet_plans'),
    # الاشتراكات والمدفوعات
    path('subscriptions/', views.my_subscriptions, name='subscriptions'),
    path('payment/<int:payment_id>/receipt/', views.payment_receipt, name='payment_receipt'),
    path('statement/', views.account_statement, name='statement'),
    path('announcements/', views.announcements, name='announcements'),

    # نظام الإشعارات
    path('notifications/', views.notifications, name='notifications'),
    path('api/unread-count/', views.unread_count_api, name='unread_count_api'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('notifications/read-all/', views.mark_all_notifications_read, name='mark_all_notifications_read'),

    # نظام الإشعارات الحقيقي (WebSockets)
    path('realtime-notifications/', views_notifications.notification_list, name='realtime_notifications'),
    path('api/notifications/<int:notification_id>/read/', views_notifications.mark_notification_read, name='mark_notification_read_api'),
    path('api/notifications/read-all/', views_notifications.mark_all_read, name='mark_all_read_api'),
    path('api/notifications/count/', views_notifications.notification_count, name='notification_count_api'),

    # نظام نقاط الولاء
    path('loyalty/', views_loyalty.loyalty_dashboard, name='loyalty_dashboard'),
    path('loyalty/redeem/', views_loyalty.redeem_points, name='redeem_points'),
    path('loyalty/rewards/', views_loyalty.loyalty_rewards, name='loyalty_rewards'),
    path('api/loyalty/claim/', views_loyalty.claim_reward, name='claim_reward'),

    # نظام المحادثة
    path('chat/', views_chat.chat_list, name='chat_list'),
    path('chat/<str:room_name>/', views_chat.chat_room, name='chat_room'),
    path('chat/start/<int:user_id>/', views_chat.start_chat, name='start_chat'),
    path('api/chat/send/', views_chat.send_message, name='send_message'),
    path('api/chat/unread-count/', views_chat.get_unread_count, name='chat_unread_count'),
    
    # نظام تحويل المتدرب إلى مدرب
    path('become-trainer/', views_trainer.become_trainer_request, name='become_trainer'),
    path('trainer-request-status/', views_trainer.trainer_request_status, name='trainer_request_status'),
    path('trainer-request/<int:request_id>/', views_trainer.trainer_request_detail, name='trainer_request_detail'),
    path('cancel-trainer-request/<int:request_id>/', views_trainer.cancel_trainer_request, name='cancel_trainer_request'),
    
    # لوحة تحكم المدرب (للمتدربين الذين تم تحويلهم)
    path('trainer-dashboard/', views_trainer.trainer_dashboard, name='trainer_dashboard'),
    path('edit-trainer-profile/', views_trainer.edit_trainer_profile, name='edit_trainer_profile'),
    
    # نظام تسجيل الحضور للمدرب
    path('trainer-attendance/', views_attendance.trainer_attendance_dashboard, name='trainer_attendance'),
    path('attendance-bulk/', views_attendance.mark_attendance_bulk, name='mark_attendance_bulk'),
    path('attendance-single/', views_attendance.mark_single_attendance, name='mark_single_attendance'),
    path('attendance-reports/', views_attendance.attendance_reports, name='attendance_reports'),
    
    # نظام إدارة الاشتراكات
    path('subscription-management/', views_subscriptions.subscription_management, name='subscription_management'),
    path('create-subscription/', views_subscriptions.create_subscription, name='create_subscription'),
    path('renew-subscription/<int:subscription_id>/', views_subscriptions.renew_subscription, name='renew_subscription'),
    path('cancel-subscription/<int:subscription_id>/', views_subscriptions.cancel_subscription, name='cancel_subscription'),
    path('subscription-details/<int:subscription_id>/', views_subscriptions.subscription_details, name='subscription_details'),
    path('expiring-subscriptions/', views_subscriptions.expiring_subscriptions, name='expiring_subscriptions'),
    path('add-payment/<int:subscription_id>/', views_subscriptions.add_payment, name='add_payment'),
    path('send-renewal-reminder/<int:subscription_id>/', views_subscriptions.send_renewal_reminder, name='send_renewal_reminder'),
    
    # نظام إدارة الأرباح للمدرب
    path('trainer-earnings/', views_earnings.trainer_earnings_dashboard, name='trainer_earnings'),
    path('trainer-earnings-details/', views_earnings.trainer_earnings_details, name='trainer_earnings_details'),
    path('trainer-withdrawals/', views_earnings.trainer_withdrawals, name='trainer_withdrawals'),
    path('create-withdrawal/', views_earnings.create_withdrawal_request, name='create_withdrawal'),
    path('trainer-commission-report/', views_earnings.trainer_commission_report, name='trainer_commission_report'),
    path('subscription-commission-details/', views_earnings.subscription_commission_details, name='subscription_commission_details'),
    path('earnings-chart-data/', views_earnings.earnings_chart_data, name='earnings_chart_data'),
    
    # نظام أكواد الخصم
    path('promo-codes/', views_promo.promo_codes_list, name='promo_codes_list'),
    path('promo-codes/create/', views_promo.create_promo_code, name='create_promo_code'),
    path('promo-codes/validate/', views_promo.validate_promo_code, name='validate_promo_code'),
    
    # نظام سجل التمارين
    path('workout-logs/', views_promo.workout_log_list, name='workout_log_list'),
    path('workout-logs/add/', views_promo.add_workout_log, name='add_workout_log'),
    
    # نظام الإحصائيات المتقدم
    path('trainer-statistics/', views_promo.trainer_statistics, name='trainer_statistics'),
    
    # نظام تجميد وتمديد الاشتراكات
    path('request-freeze/<int:subscription_id>/', views_freeze.request_freeze, name='request_freeze'),
    path('manage-freeze-requests/', views_freeze.manage_freeze_requests, name='manage_freeze_requests'),
    path('approve-freeze/<int:freeze_id>/', views_freeze.approve_freeze, name='approve_freeze'),
    path('reject-freeze/<int:freeze_id>/', views_freeze.reject_freeze, name='reject_freeze'),
    path('extend-subscription/<int:subscription_id>/', views_freeze.extend_subscription, name='extend_subscription'),
    
    # نظام البطاقات الرقمية
    path('my-card/', views_freeze.my_digital_card, name='my_digital_card'),
    path('scan-card/', views_freeze.scan_card, name='scan_card'),
    
    # نظام Arduino + Barcode Scanner
    path('api/arduino/barcode-attendance/', views_arduino.arduino_barcode_attendance, name='arduino_barcode_attendance'),
    path('api/arduino/ping/', views_arduino.arduino_ping, name='arduino_ping'),
    path('arduino-dashboard/', views_arduino.arduino_dashboard, name='arduino_dashboard'),
    
    # نظام البوابات الإلكترونية
    path('gates/', views_gate.gate_list, name='gate_list'),
    path('gates/<str:gate_id>/', views_gate.gate_detail, name='gate_detail'),
    path('gates/<str:gate_id>/control/', views_gate.gate_control, name='gate_control'),
    path('gates-logs/', views_gate.gate_logs, name='gate_logs'),
    path('api/gates/<str:gate_id>/status/', views_gate.gate_api_status, name='gate_api_status'),
    path('api/gates/<str:gate_id>/log/', views_gate.gate_api_log, name='gate_api_log'),
    path('emergency-mode/', views_gate.emergency_mode, name='emergency_mode'),
    path('emergency-mode/<int:emergency_id>/resolve/', views_gate.resolve_emergency, name='resolve_emergency'),
]
