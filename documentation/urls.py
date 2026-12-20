from django.urls import path
from . import views

app_name = 'documentation'

urlpatterns = [
    path('', views.documentation_dashboard, name='dashboard'),
    path('student-files/', views.student_files_list, name='student_files_list'),
    path('student-files/<int:file_id>/', views.student_file_detail, name='student_file_detail'),
    path('signatures/', views.signatures_list, name='signatures_list'),
    path('signatures/<int:signature_id>/', views.signature_detail, name='signature_detail'),
    path('certificates/', views.certificates_list, name='certificates_list'),
    path('certificates/<int:certificate_id>/', views.certificate_detail, name='certificate_detail'),
    path('cloud-archive/', views.cloud_archive_list, name='cloud_archive_list'),
    path('cloud-archive/<int:archive_id>/', views.cloud_archive_detail, name='cloud_archive_detail'),
]
