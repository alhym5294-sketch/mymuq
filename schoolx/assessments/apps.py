from django.apps import AppConfig


class AssessmentsConfig(AppConfig):
    name = "schoolx.assessments"
    label = "sx_assessments"
    default_auto_field = "django.db.models.BigAutoField"
    verbose_name = "الامتحانات والدرجات والنتائج والشهادات"
