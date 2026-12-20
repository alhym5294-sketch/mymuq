from django.urls import path
from django.views.generic import TemplateView
from . import views

app_name = 'school'

urlpatterns = [
    path('', TemplateView.as_view(template_name='school/index.html'), name='index'),
    path('login/', TemplateView.as_view(template_name='school/login.html'), name='login'),
    path('dashboard/', TemplateView.as_view(template_name='school/dashboard.html'), name='dashboard'),
    path('students/', TemplateView.as_view(template_name='school/students.html'), name='students'),
    path('teachers/', TemplateView.as_view(template_name='school/teachers.html'), name='teachers'),
    path('classes/', TemplateView.as_view(template_name='school/classes.html'), name='classes'),
    path('subjects/', TemplateView.as_view(template_name='school/subjects.html'), name='subjects'),
    path('attendance/', TemplateView.as_view(template_name='school/attendance.html'), name='attendance'),
    path('grades/', TemplateView.as_view(template_name='school/grades.html'), name='grades'),
    path('schedule/', TemplateView.as_view(template_name='school/schedule.html'), name='schedule'),
    path('finance/', TemplateView.as_view(template_name='school/finance.html'), name='finance'),
    path('reports/', TemplateView.as_view(template_name='school/reports.html'), name='reports'),
    path('settings/', TemplateView.as_view(template_name='school/settings.html'), name='settings'),
    path('homework/', TemplateView.as_view(template_name='school/homework.html'), name='homework'),
    path('exams/', TemplateView.as_view(template_name='school/exams.html'), name='exams'),
    path('certificates/', TemplateView.as_view(template_name='school/certificates.html'), name='certificates'),
    path('messages/', TemplateView.as_view(template_name='school/messages.html'), name='messages'),
    path('activities/', TemplateView.as_view(template_name='school/activities.html'), name='activities'),
    path('library/', TemplateView.as_view(template_name='school/library.html'), name='library'),
    path('create-teacher/', views.create_teacher_account, name='create_teacher'),
    path('super-admin/', views.super_admin_dashboard, name='super_admin'),
    path('create-school/', views.create_school_account, name='create_school'),
    # تسجيل الدخول الحقيقي
    path('auth/login/', views.school_login_view, name='auth_login'),
    path('auth/logout/', views.school_logout_view, name='auth_logout'),
]
