"""Isolated settings for testing migrations against a COPY of the live database.

Refuses to run unless the DB file is one of the tools_dev/sidecheck_* scratch copies,
so db.sqlite3 can never be touched by accident.
"""
import os

from dalal_project.settings import *  # noqa: F401,F403

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COPY_PATH = os.environ.get(
    "SIDE_DB_NAME", os.path.join(BASE, "tools_dev", "sidecheck_livecopy.sqlite3")
)
assert os.path.basename(COPY_PATH).startswith("sidecheck_"), COPY_PATH

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": COPY_PATH,
        "TEST": {"NAME": os.path.join(BASE, "tools_dev", "sidecheck_test.sqlite3")},
    }
}
