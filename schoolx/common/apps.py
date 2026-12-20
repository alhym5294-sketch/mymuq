from django.apps import AppConfig


class CommonConfig(AppConfig):
    name = "schoolx.common"
    label = "sx_common"
    default_auto_field = "django.db.models.BigAutoField"
    verbose_name = "أساسات مشتركة"
