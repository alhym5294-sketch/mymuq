from django.urls import path
from . import views

app_name = 'medical'

urlpatterns = [
    path('', views.index_view, name='index'),
    path('patient-dashboard/', views.patient_dashboard, name='patient_dashboard'),
    path('doctor-dashboard/', views.doctor_dashboard, name='doctor_dashboard'),
    path('union-dashboard/', views.union_dashboard, name='union_dashboard'),
    path('super-admin/', views.medical_super_admin, name='super_admin'),
    path('appointments/', views.appointment_list, name='appointment_list'),
    path('appointments/create/', views.appointment_create, name='appointment_create'),
    path('appointments/<int:pk>/', views.appointment_detail, name='appointment_detail'),
    path('prescriptions/', views.prescription_list, name='prescription_list'),
    path('prescriptions/<int:pk>/', views.prescription_detail, name='prescription_detail'),
    path('tests/', views.medical_test_list, name='test_list'),
    path('tests/<int:pk>/', views.medical_test_detail, name='test_detail'),
]
