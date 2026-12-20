from django.apps import AppConfig


class AcademicsConfig(AppConfig):
    name = "schoolx.academics"
    label = "sx_academics"
    default_auto_field = "django.db.models.BigAutoField"
    verbose_name = "السنوات والصفوف والمواد والجداول"
