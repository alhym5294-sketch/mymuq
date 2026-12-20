from django.apps import AppConfig


class FinanceConfig(AppConfig):
    name = "schoolx.finance"
    label = "sx_finance"
    default_auto_field = "django.db.models.BigAutoField"
    verbose_name = "الرسوم والمدفوعات"
