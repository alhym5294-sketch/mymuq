"""One-time provisioning for a self-contained TOX desktop installation."""

from __future__ import annotations

import json
import os
from pathlib import Path

from django.contrib.auth.models import User
from django.db import transaction

from .licensing import LicenseError, create_license_key
from .models import UserProfile


def provision_desktop_installation() -> None:
    """Create supplied accounts/licence once, without resetting live access."""
    source = str(os.environ.get("TOX_DESKTOP_PROVISION_FILE") or "").strip()
    if not source:
        return
    try:
        data = json.loads(Path(source).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return
    if not isinstance(data, dict):
        return

    reset = os.environ.get("TOX_RESET_BOOTSTRAP") == "1"
    with transaction.atomic():
        for spec in (data.get("superAdmin"), data.get("businessAdmin")):
            if not isinstance(spec, dict):
                continue
            username = str(spec.get("username") or "").strip()
            password = str(spec.get("password") or "")
            role = str(spec.get("role") or "admin")
            if not username or not password or role not in {"admin", "super_admin"}:
                continue
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"is_staff": True, "is_superuser": role == "super_admin"},
            )
            if created or reset:
                user.set_password(password)
            user.is_active = True
            user.is_staff = True
            user.is_superuser = role == "super_admin"
            user.save()
            UserProfile.objects.update_or_create(
                user=user,
                defaults={"role": role, "permissions": {}},
            )

        license_spec = data.get("license")
        if not isinstance(license_spec, dict):
            return
        raw_key = str(license_spec.get("key") or "").strip()
        if not raw_key:
            return
        try:
            create_license_key(
                customer_name=str(license_spec.get("customerName") or "TOX Desktop"),
                customer_reference=str(license_spec.get("customerReference") or "desktop"),
                max_devices=max(1, int(license_spec.get("maxDevices") or 1)),
                notes="Initial desktop licence",
                raw_key=raw_key,
            )
        except LicenseError as error:
            if error.code != "LICENSE_KEY_EXISTS":
                raise
