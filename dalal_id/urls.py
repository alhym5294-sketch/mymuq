from django.urls import path

from . import views

app_name = 'dalal_id'

urlpatterns = [
    # حسابي ولوحة المستخدم
    path('dashboard/', views.dashboard, name='dashboard'),
    path('join/<str:code>/', views.join_project, name='join'),
    path('join/<int:pk>/cancel/', views.cancel_join_request, name='cancel_join'),
    path('sessions/', views.my_sessions, name='sessions'),
    # API خفيفة
    path('api/my-projects/', views.api_my_projects, name='api_my_projects'),
    path('api/access/<str:code>/', views.api_project_access, name='api_access'),
    # لوحة مدير المنصة
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/projects/', views.admin_projects, name='admin_projects'),
    path('admin/users/', views.admin_users, name='admin_users'),
    path('admin/memberships/', views.admin_memberships, name='admin_memberships'),
    path('admin/join-requests/', views.admin_join_requests, name='admin_join_requests'),
    path('admin/audit/', views.admin_audit, name='admin_audit'),
    path('admin/logins/', views.admin_logins, name='admin_logins'),
]
