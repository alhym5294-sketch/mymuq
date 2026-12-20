from django.urls import path
from . import views
from . import views_earnings
from . import views_tasks

app_name = 'admin_panel'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('tasks/tick/', views_tasks.scheduled_tasks_tick, name='scheduled_tick'),
    path('users/', views.users_list, name='users_list'),
    path('users/<int:user_id>/', views.user_detail, name='user_detail'),
    path('subscriptions/', views.subscriptions_list, name='subscriptions_list'),
    path('financial-report/', views.financial_report, name='financial_report'),
    path('advanced-statistics/', views.advanced_statistics, name='advanced_statistics'),
    path('loyalty-points/', views.loyalty_points_list, name='loyalty_points_list'),
    path('loyalty-points/<int:user_id>/', views.loyalty_points_detail, name='loyalty_points_detail'),
    path('rewards/', views.rewards_list, name='rewards_list'),
    path('rewards/create/', views.reward_create, name='reward_create'),
    path('trainer-requests/', views.trainer_requests, name='trainer_requests'),
    path('trainer-requests/<int:request_id>/approve/', views.approve_trainer_request, name='approve_trainer_request'),
    path('trainer-requests/<int:request_id>/reject/', views.reject_trainer_request, name='reject_trainer_request'),
    path('announcements/', views.announcements_list, name='announcements_list'),
    path('announcements/create/', views.announcement_create, name='announcement_create'),
    path('announcements/<int:announcement_id>/edit/', views.announcement_edit, name='announcement_edit'),
    path('announcements/<int:announcement_id>/delete/', views.announcement_delete, name='announcement_delete'),
    path('sport-categories/', views.sport_categories_list, name='sport_categories_list'),
    path('sport-categories/create/', views.sport_category_create, name='sport_category_create'),
    path('sport-categories/<int:category_id>/edit/', views.sport_category_edit, name='sport_category_edit'),
    path('sport-categories/<int:category_id>/delete/', views.sport_category_delete, name='sport_category_delete'),
    path('trainer-account-request/', views.trainer_account_request, name='trainer_account_request'),
    path('trainer-account-request-page/', views.trainer_account_request_page, name='trainer_account_request_page'),
    path('announcements-page/', views.announcements_page, name='announcements_page'),
    path('trainer-account-requests/', views.trainer_account_requests_list, name='trainer_account_requests_list'),
    path('trainer-account-requests/<int:request_id>/approve/', views.approve_trainer_account_request, name='approve_trainer_account_request'),
    path('trainer-account-requests/<int:request_id>/reject/', views.reject_trainer_account_request, name='reject_trainer_account_request'),
    path('api/statistics/', views.statistics_api, name='statistics_api'),
    path('search/', views.global_search, name='global_search'),
    path('earnings/commission-rates/', views_earnings.commission_rates, name='earnings_commission_rates'),
    path('earnings/withdrawals/', views_earnings.withdrawal_requests, name='earnings_withdrawals'),
    path('earnings/withdrawals/<int:withdrawal_id>/review/', views_earnings.review_withdrawal, name='review_withdrawal'),
    path('earnings/records/', views_earnings.earnings_records, name='earnings_records'),
    path('earnings/records/<int:earning_id>/toggle-paid/', views_earnings.toggle_earning_paid, name='toggle_earning_paid'),

    # نظام الحضور الذكي
    path('smart-attendance/', views.smart_attendance, name='smart_attendance'),
    path('smart-attendance/qr-scanner/', views.qr_scanner_page, name='qr_scanner'),
    path('smart-attendance/face-recognition/', views.face_recognition_page, name='face_recognition'),
    path('smart-attendance/devices/', views.attendance_devices_list, name='attendance_devices_list'),
    path('smart-attendance/devices/create/', views.attendance_device_create, name='attendance_device_create'),
    path('smart-attendance/devices/<int:device_id>/edit/', views.attendance_device_edit, name='attendance_device_edit'),
    path('smart-attendance/devices/<int:device_id>/delete/', views.attendance_device_delete, name='attendance_device_delete'),
    path('smart-attendance/report/', views.biometric_attendance_report, name='biometric_attendance_report'),

    # حسابات النوادي الرياضية
    path('gym-accounts/', views.gym_accounts_list, name='gym_accounts_list'),
    path('gym-accounts/create/', views.gym_account_create, name='gym_account_create'),
    path('gym-accounts/<int:gym_id>/', views.gym_account_detail, name='gym_account_detail'),
    path('gym-accounts/<int:gym_id>/manager/create/', views.gym_manager_create, name='gym_manager_create'),
    path('gym-manager/create/', views.gym_manager_create_direct, name='gym_manager_create_direct'),

    # لوحة تحكم النادي
    path('gym-dashboard/', views.gym_dashboard, name='gym_dashboard'),
    path('gym-dashboard/trainer/create/', views.gym_trainer_create, name='gym_trainer_create'),
    path('gym-dashboard/trainee/create/', views.gym_trainee_create, name='gym_trainee_create'),

    # التقارير المتقدمة
    path('reports/', views.reports_list, name='reports_list'),
    path('reports/create/', views.report_create, name='report_create'),

    # الإشعارات
    path('notifications/', views.notifications_list, name='notifications_list'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),

    # التقييمات
    path('reviews/', views.reviews_list, name='reviews_list'),
    path('reviews/<int:review_id>/approve/', views.review_approve, name='review_approve'),

    # ميزات GYM
    path('gym/training-programs/', views.gym_training_programs_list, name='gym_training_programs_list'),
    path('gym/bookings/', views.gym_bookings_list, name='gym_bookings_list'),
    path('gym/body-measurements/', views.gym_body_measurements_list, name='gym_body_measurements_list'),
    path('gym/challenges/', views.gym_challenges_list, name='gym_challenges_list'),
    path('gym/performance-evaluations/', views.gym_performance_evaluations_list, name='gym_performance_evaluations_list'),
    path('gym/loyalty-points/', views.gym_loyalty_points_list, name='gym_loyalty_points_list'),
    path('gym/meal-plans/', views.gym_meal_plans_list, name='gym_meal_plans_list'),
    path('gym/consultations/', views.gym_consultations_list, name='gym_consultations_list'),
    path('gym/support-tickets/', views.gym_support_tickets_list, name='gym_support_tickets_list'),
    path('gym/analytics/', views.gym_analytics_list, name='gym_analytics_list'),
    path('gym/equipment/', views.gym_equipment_list, name='gym_equipment_list'),
    path('gym/inventory/', views.gym_inventory_list, name='gym_inventory_list'),
    path('gym/subscriptions/', views.gym_subscriptions_list, name='gym_subscriptions_list'),
    path('gym/transactions/', views.gym_transactions_list, name='gym_transactions_list'),
    path('gym/invoices/', views.gym_invoices_list, name='gym_invoices_list'),
    path('gym/service-reviews/', views.gym_service_reviews_list, name='gym_service_reviews_list'),
    path('gym/trainer-reviews/', views.gym_trainer_reviews_list, name='gym_trainer_reviews_list'),
    path('gym/chat-rooms/', views.gym_chat_rooms_list, name='gym_chat_rooms_list'),
    path('gym/blog-posts/', views.gym_blog_posts_list, name='gym_blog_posts_list'),
    path('gym/training-videos/', views.gym_training_videos_list, name='gym_training_videos_list'),
    path('gym/educational-articles/', views.gym_educational_articles_list, name='gym_educational_articles_list'),
    path('gym/health-metrics/', views.gym_health_metrics_list, name='gym_health_metrics_list'),
    path('gym/workout-sessions/', views.gym_workout_sessions_list, name='gym_workout_sessions_list'),
    path('gym/wearable-devices/', views.gym_wearable_devices_list, name='gym_wearable_devices_list'),
    path('gym/notifications/', views.gym_notifications_list, name='gym_notifications_list'),
    path('gym/sms-campaigns/', views.gym_sms_campaigns_list, name='gym_sms_campaigns_list'),
    path('gym/recipes/', views.gym_recipes_list, name='gym_recipes_list'),
    path('gym/nutrition-plans/', views.gym_nutrition_plans_list, name='gym_nutrition_plans_list'),
    path('gym/supplements/', views.gym_supplements_list, name='gym_supplements_list'),
    path('gym/events/', views.gym_events_list, name='gym_events_list'),
    path('gym/event-registrations/', views.gym_event_registrations_list, name='gym_event_registrations_list'),
    path('gym/custom-reports/', views.gym_custom_reports_list, name='gym_custom_reports_list'),
    path('gym/report-schedules/', views.gym_report_schedules_list, name='gym_report_schedules_list'),
    path('gym/dashboard-widgets/', views.gym_dashboard_widgets_list, name='gym_dashboard_widgets_list'),
    path('gym/dashboards/', views.gym_dashboards_list, name='gym_dashboards_list'),
    path('gym/data-exports/', views.gym_data_exports_list, name='gym_data_exports_list'),
    path('gym/marketing-campaigns/', views.gym_marketing_campaigns_list, name='gym_marketing_campaigns_list'),
    path('gym/landing-pages/', views.gym_landing_pages_list, name='gym_landing_pages_list'),
    path('gym/access-logs/', views.gym_access_logs_list, name='gym_access_logs_list'),
    path('gym/security-alerts/', views.gym_security_alerts_list, name='gym_security_alerts_list'),
    path('gym/accounts/', views.gym_accounts_list, name='gym_accounts_list'),
    path('gym/journal-entries/', views.gym_journal_entries_list, name='gym_journal_entries_list'),
    path('gym/tax-rates/', views.gym_tax_rates_list, name='gym_tax_rates_list'),

    # APIs
    path('api/qr-scan/', views.api_qr_scan, name='api_qr_scan'),
    path('api/face-recognition/', views.api_face_recognition, name='api_face_recognition'),
]
