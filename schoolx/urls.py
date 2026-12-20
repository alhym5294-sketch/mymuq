"""مسارات نظام المدارس (schoolx) — مدمجة تحت بادئة /schoolx/ في dalal_project."""
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path, re_path
from rest_framework.routers import DefaultRouter

from schoolx.accounts import views as accounts_views
from schoolx.academics import views as academics_views
from schoolx.assessments import views as assessments_views
from schoolx.attendance import views as attendance_views
from schoolx.common import views as common_views
from schoolx.comms import views as comms_views
from schoolx.finance import views as finance_views
from schoolx.hr import views as hr_views
from schoolx.operations import views as operations_views
from schoolx.reporting import views as reporting_views
from schoolx.schools import views as schools_views
from schoolx.students import views as students_views
from schoolx.wellness import views as wellness_views
from schoolx.extras import views as extras_views

router = DefaultRouter()
router.register('schools', schools_views.SchoolViewSet, basename='school')
router.register('academic-years', schools_views.AcademicYearViewSet, basename='academic-year')
router.register('stages', academics_views.StageViewSet, basename='stage')
router.register('subjects', academics_views.SubjectViewSet, basename='subject')
router.register('sections', academics_views.SectionViewSet, basename='section')
router.register('classes', academics_views.SchoolClassViewSet, basename='class')
router.register('teaching-assignments', academics_views.TeachingAssignmentViewSet,
                basename='teaching-assignment')
router.register('students', students_views.StudentViewSet, basename='student')
router.register('guardians', students_views.GuardianViewSet, basename='guardian')
router.register('student-guardians', students_views.StudentGuardianViewSet,
                basename='student-guardian')
router.register('enrollments', students_views.EnrollmentViewSet, basename='enrollment')
router.register('admissions', students_views.AdmissionViewSet, basename='admission')
router.register('staff', hr_views.StaffProfileViewSet, basename='staff')
router.register('leaves', hr_views.LeaveRequestViewSet, basename='leave')
router.register('payroll-runs', hr_views.PayrollRunViewSet, basename='payroll-run')
router.register('payroll-entries', hr_views.PayrollEntryViewSet, basename='payroll-entry')
router.register('staff-attendance', hr_views.AttendanceLogViewSet, basename='staff-attendance')
router.register('attendance-periods', attendance_views.AttendancePeriodViewSet,
                basename='attendance-period')
router.register('attendance-entries', attendance_views.AttendanceEntryViewSet,
                basename='attendance-entry')
router.register('roles', accounts_views.RoleViewSet, basename='role')
router.register('memberships', accounts_views.MembershipViewSet, basename='membership')
router.register('fees', finance_views.StudentFeeViewSet, basename='fee')
router.register('installments', finance_views.InstallmentViewSet, basename='installment')
router.register('payments', finance_views.PaymentViewSet, basename='payment')
router.register('expenses', finance_views.ExpenseViewSet, basename='expense')
router.register('exams', assessments_views.ExamViewSet, basename='exam')
router.register('exam-questions', assessments_views.ExamQuestionViewSet, basename='exam-question')
router.register('exam-attempts', assessments_views.ExamAttemptViewSet, basename='exam-attempt')
router.register('grades', assessments_views.GradeViewSet, basename='grade')
router.register('certificates', assessments_views.CertificateViewSet, basename='certificate')
router.register('health-records', wellness_views.HealthRecordViewSet, basename='health-record')
router.register('health-visits', wellness_views.HealthVisitViewSet, basename='health-visit')
router.register('vaccinations', wellness_views.VaccinationViewSet, basename='vaccination')
router.register('medications', wellness_views.MedicationOrderViewSet, basename='medication')
router.register('behavior-incidents', wellness_views.BehaviorIncidentViewSet,
                basename='behavior-incident')
router.register('behavior-profiles', wellness_views.BehaviorProfileViewSet,
                basename='behavior-profile')
router.register('behavior-certificates', wellness_views.BehaviorCertificateViewSet,
                basename='behavior-certificate')
router.register('guardian-notifications', wellness_views.GuardianNotificationViewSet,
                basename='guardian-notification')
router.register('achievements', wellness_views.AchievementViewSet, basename='achievement')
router.register('rewards', wellness_views.RewardViewSet, basename='reward')
router.register('reward-redemptions', wellness_views.RewardRedemptionViewSet,
                basename='reward-redemption')

# النقل والمكتبة والمخزون والمرافق والمقاصف والأرشيف
router.register('buses', operations_views.BusViewSet, basename='bus')
router.register('drivers', operations_views.DriverViewSet, basename='driver')
router.register('transport-routes', operations_views.RouteViewSet, basename='transport-route')
router.register('transport-stops', operations_views.StopViewSet, basename='transport-stop')
router.register('transport-alerts', operations_views.TransportAlertViewSet,
                basename='transport-alert')
router.register('student-transport-routes', operations_views.StudentRouteViewSet,
                basename='student-transport-route')
router.register('books', operations_views.BookViewSet, basename='book')
router.register('book-copies', operations_views.BookCopyViewSet, basename='book-copy')
router.register('library-loans', operations_views.LoanViewSet, basename='library-loan')
router.register('inventory-items', operations_views.InventoryItemViewSet,
                basename='inventory-item')
router.register('stock-movements', operations_views.StockMovementViewSet,
                basename='stock-movement')
router.register('facilities', operations_views.FacilityViewSet, basename='facility')
router.register('facility-bookings', operations_views.FacilityBookingViewSet,
                basename='facility-booking')
router.register('resources', operations_views.ResourceViewSet, basename='resource')
router.register('resource-bookings', operations_views.ResourceBookingViewSet,
                basename='resource-booking')
router.register('store-products', operations_views.StoreProductViewSet,
                basename='store-product')
router.register('store-sales', operations_views.StoreSaleViewSet,
                basename='store-sale')
router.register('school-trips', operations_views.SchoolTripViewSet,
                basename='school-trip')
router.register('trip-enrollments', operations_views.TripEnrollmentViewSet,
                basename='trip-enrollment')
router.register('vehicles', operations_views.VehicleViewSet,
                basename='vehicle')
router.register('meals', operations_views.MealViewSet, basename='meal')
router.register('cafeteria-sales', operations_views.CafeteriaSaleViewSet,
                basename='cafeteria-sale')
router.register('archive-documents', operations_views.ArchiveDocumentViewSet,
                basename='archive-document')

# الإعلانات والمراسلات والإشعارات والاجتماعات والفعاليات والاستبيانات
router.register('announcements', comms_views.AnnouncementViewSet, basename='announcement')
router.register('messages', comms_views.InternalMessageViewSet, basename='message')
router.register('notifications', comms_views.NotificationViewSet, basename='notification')
router.register('meetings', comms_views.MeetingViewSet, basename='meeting')
router.register('events', comms_views.SchoolEventViewSet, basename='event')
router.register('surveys', comms_views.SurveyViewSet, basename='survey')
router.register('survey-questions', comms_views.SurveyQuestionViewSet,
                basename='survey-question')
router.register('survey-responses', comms_views.SurveyResponseViewSet,
                basename='survey-response')

# التقارير المخصصة ولوحات التحكم والتحليلات والتنبؤات والتنبيهات الذكية
router.register('custom-reports', reporting_views.CustomReportViewSet,
                basename='custom-report')
router.register('report-executions', reporting_views.ReportExecutionViewSet,
                basename='report-execution')
router.register('dashboards', reporting_views.DashboardViewSet,
                basename='dashboard')
router.register('dashboard-widgets', reporting_views.DashboardWidgetViewSet,
                basename='dashboard-widget')
router.register('saved-analyses', reporting_views.SavedAnalysisViewSet,
                basename='saved-analysis')
router.register('time-series-data', reporting_views.TimeSeriesDataViewSet,
                basename='time-series-data')
router.register('ai-insights', reporting_views.AIInsightViewSet,
                basename='ai-insight')
router.register('performance-predictions', reporting_views.PerformancePredictionViewSet,
                basename='performance-prediction')
router.register('pattern-analyses', reporting_views.PatternAnalysisViewSet,
                basename='pattern-analysis')
router.register('smart-alerts', reporting_views.SmartAlertViewSet,
                basename='smart-alert')


# الأنظمة الإضافية الجديدة
router.register('gamification-points', extras_views.GamificationPointsViewSet, basename='gamification-points')
router.register('badges', extras_views.BadgeViewSet, basename='badge')
router.register('student-badges', extras_views.StudentBadgeViewSet, basename='student-badge')
router.register('challenges', extras_views.ChallengeViewSet, basename='challenge')
router.register('gamification-rewards', extras_views.RewardViewSet, basename='gamification-reward')
router.register('points-transactions', extras_views.PointsTransactionViewSet, basename='points-transaction')
router.register('equipment', extras_views.EquipmentViewSet, basename='equipment')
router.register('equipment-rentals', extras_views.EquipmentRentalViewSet, basename='equipment-rental')
router.register('feedback-surveys', extras_views.SurveyViewSet, basename='feedback-survey')
router.register('feedback-questions', extras_views.SurveyQuestionViewSet, basename='feedback-question')
router.register('feedback', extras_views.FeedbackViewSet, basename='feedback')
router.register('complaints', extras_views.ComplaintViewSet, basename='complaint')


urlpatterns = [
    path('healthz/', lambda request: JsonResponse({'status': 'ok'}), name='healthz'),
    path('admin/', include((admin.site.get_urls(), 'admin'), namespace='schoolx_admin')),

    path('api/auth/login/', accounts_views.LoginView.as_view(), name='api-login'),
    path('api/auth/csrf/', accounts_views.CsrfTokenView.as_view(), name='api-csrf'),
    path('api/auth/logout/', accounts_views.LogoutView.as_view(), name='api-logout'),
    path('api/auth/session/', accounts_views.SessionView.as_view(), name='api-session'),
    path('api/auth/school/', accounts_views.SchoolSwitchView.as_view(), name='api-school-switch'),
    path('api/auth/change-password/', accounts_views.ChangePasswordView.as_view(),
         name='api-change-password'),
    path('api/auth/forgot-password/', accounts_views.ForgotPasswordView.as_view(),
         name='api-forgot-password'),
    path('api/auth/reset-password/', accounts_views.ResetPasswordView.as_view(),
         name='api-reset-password'),
    path('api/auth/permissions/', accounts_views.PermissionCatalogView.as_view(),
         name='api-permission-catalog'),

    # تقارير قراءة فقط تحت reports.view
    path('api/reports/overview/', reporting_views.OverviewReportView.as_view(),
         name='report-overview'),
    path('api/reports/attendance/', reporting_views.AttendanceDailyReportView.as_view(),
         name='report-attendance'),
    path('api/reports/grades/', reporting_views.GradesBySubjectReportView.as_view(),
         name='report-grades'),
    path('api/reports/finance/', reporting_views.FinanceMonthlyReportView.as_view(),
         name='report-finance'),
    path('api/reports/enrollments/', reporting_views.EnrollmentByClassReportView.as_view(),
         name='report-enrollments'),
    path('api/reports/executive-summary/',
         reporting_views.ExecutiveSummaryReportView.as_view(),
         name='report-executive-summary'),
    path('api/', include(router.urls)),

    # الواجهة الحالية: صفحات HTML في الجذر ومجلدات الأصول المحددة فقط
    re_path(r'^(?P<relative>[A-Za-z0-9._-]+\.html)$', common_views.frontend_page),
    re_path(r'^assets/(?P<relative>.+)$', common_views.frontend_asset),
    re_path(r'^(?P<relative>(?:css|js|locales|assets)/.+)$', common_views.frontend_asset),
    path('', common_views.frontend_page, {'relative': 'index.html'}),
]
