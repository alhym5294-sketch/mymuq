from django.conf import settings
from django.db import migrations


OWNER_MODELS = (
    "warehouse",
    "product",
    "productunit",
    "client",
    "supplier",
    "employee",
    "expense",
    "invoice",
    "purchase",
    "returndocument",
    "clientpayment",
    "supplierpayment",
    "accountmovement",
)


def backfill_legacy_owners(apps, schema_editor):
    User = apps.get_model(*settings.AUTH_USER_MODEL.split("."))
    UserProfile = apps.get_model("erp", "UserProfile")

    # Existing owner-less data predates tenant isolation. Assign it only to a
    # real manager account; never to the control-plane super admin.
    manager_id = (
        UserProfile.objects.filter(role="admin")
        .exclude(user__username="super_admin")
        .order_by("user_id")
        .values_list("user_id", flat=True)
        .first()
    )
    if not manager_id:
        manager_id = (
            User.objects.filter(is_superuser=True)
            .exclude(username="super_admin")
            .order_by("id")
            .values_list("id", flat=True)
            .first()
        )
    if not manager_id:
        return

    for model_name in OWNER_MODELS:
        model = apps.get_model("erp", model_name)
        model.objects.filter(owner__isnull=True).update(owner_id=manager_id)


def reverse_backfill(apps, schema_editor):
    # Do not erase ownership on rollback; that would destroy the tenant map.
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("erp", "0034_accountmovement_owner_client_owner_and_more"),
    ]

    operations = [
        migrations.RunPython(backfill_legacy_owners, reverse_backfill),
    ]
