from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "schoolx.accounts"
    label = "sx_accounts"
    default_auto_field = "django.db.models.BigAutoField"
    verbose_name = "الحسابات والتوثيق"
