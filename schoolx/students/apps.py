from django.apps import AppConfig


class StudentsConfig(AppConfig):
    name = "schoolx.students"
    label = "sx_students"
    default_auto_field = "django.db.models.BigAutoField"
    verbose_name = "الطلاب وأولياء الأمور والقبول"
