from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('', views.login_page_view, name='login'),
    path('login-submit/', views.login_view, name='login_submit'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('check-username/', views.check_username, name='check_username'),
]
