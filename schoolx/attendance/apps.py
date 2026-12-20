from django.apps import AppConfig


class AttendanceConfig(AppConfig):
    name = "schoolx.attendance"
    label = "sx_attendance"
    default_auto_field = "django.db.models.BigAutoField"
    verbose_name = "الحضور والغياب"
