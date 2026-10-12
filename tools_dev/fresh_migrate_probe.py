"""Probe: run a full `migrate` against a throwaway sqlite file to see exactly
which migration first breaks a fresh database. Never touches db.sqlite3."""
import os
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["DJANGO_SETTINGS_MODULE"] = "tools_dev.probe_settings"
os.environ.setdefault("SECRET_KEY", "probe-only")

PROBE = os.path.join(ROOT, "tools_dev", os.environ.get("FRESH_PROBE_FILE", "fresh_probe.sqlite3"))
assert os.path.basename(PROBE).startswith("fresh_probe"), PROBE
os.environ["FRESH_PROBE_NAME"] = PROBE

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.db import connections  # noqa: E402

current = os.path.abspath(str(connections.databases["default"]["NAME"]))
assert current == PROBE, f"probe is pointed at {current}, expected {PROBE}"
print("probe db:", current)
if os.path.exists(PROBE):
    os.remove(PROBE)

verbosity = int(sys.argv[1]) if len(sys.argv) > 1 else 0
try:
    call_command("migrate", run_syncdb=True, verbosity=verbosity, no_input=True)
    print("FRESH MIGRATE OK")
except Exception:
    print("FRESH MIGRATE FAILED")
    traceback.print_exc()
    print("--- applied migrations so far:")
    try:
        with connections["default"].cursor() as c:
            c.execute("SELECT app, name FROM django_migrations ORDER BY id")
            rows = c.fetchall()
        print("count:", len(rows))
        print("last:", [r[1] for r in rows[-3:]] if rows else "none")
    except Exception as e:
        print("could not read django_migrations:", e)
