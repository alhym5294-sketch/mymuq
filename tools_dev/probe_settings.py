"""Isolated settings module for `migrate` probes. NEVER point real code at db.sqlite3.

The DB name is absolute and checked by tools_dev/fresh_migrate_probe.py before it runs.
"""
import os

from dalal_project.settings import *  # noqa: F401,F403

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE_PATH = os.environ.get(
    "FRESH_PROBE_NAME", os.path.join(BASE, "tools_dev", "fresh_probe.sqlite3")
)
assert os.path.basename(PROBE_PATH).startswith("fresh_probe"), PROBE_PATH

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": PROBE_PATH,
        "TEST": {"NAME": os.path.join(BASE, "tools_dev", "fresh_probe_test.sqlite3")},
    }
}
