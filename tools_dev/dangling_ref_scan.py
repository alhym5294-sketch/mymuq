"""Find unresolved (dangling) model references in the final migration state
without rendering StateApps -- that render is what raises ValueError in `migrate`."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["DJANGO_SETTINGS_MODULE"] = "tools_dev.probe_settings"
os.environ.setdefault("SECRET_KEY", "probe-only")

import django  # noqa: E402

django.setup()

from django.apps import apps as django_apps  # noqa: E402
from django.db import connections  # noqa: E402
from django.db.migrations.loader import MigrationLoader  # noqa: E402
from django.db.migrations.state import ProjectState  # noqa: E402

loader = MigrationLoader(connections["default"], ignore_no_migrations=True)
graph = loader.graph
leaf = max((k for k in loader.disk_migrations if k[0] == "properties"), key=lambda k: int(k[1].split("_")[0]))
props = [k for k in graph.forwards_plan(leaf) if k[0] == "properties"]
props.sort(key=lambda k: int(k[1].split("_")[0]))
print("properties migrations in plan:", len(props), "leaf:", leaf[1])

state = ProjectState()
for app, name in props:
    state = loader.disk_migrations[app, name].mutate_state(state, preserve=False)

labels = {f"{a}.{m}".lower() for (a, m) in state.models}
print("models in final state:", len(labels))

real = set()
for m in django_apps.get_models():
    real.add(f"{m._meta.app_label}.{m._meta.model_name}".lower())

dangling = []
for (app_label, model_name), ms in sorted(state.models.items()):
    cur = f"{app_label}.{model_name}"
    for fname, field in ms.fields.items():
        rel = getattr(field, "remote_field", None)
        cand = []
        if rel is not None:
            rm = getattr(rel, "model", None)
            if isinstance(rm, str):
                cand.append(rm)
            th = getattr(rel, "through", None)
            if isinstance(th, str):
                cand.append(th)
        sw = getattr(field, "swappable", None)
        if isinstance(sw, str) and sw != "settings.AUTH_USER_MODEL":
            cand.append(sw)
        for t in cand:
            key = (t if "." in t else f"{app_label}.{t}").lower()
            if key == "settings.auth_user_model":
                continue
            if key not in labels and not (key.split(".")[0] != "properties" and key in real):
                dangling.append((cur, fname, type(field).__name__, t))

print("\n--- dangling references in final migration state ---")
for cur, fname, fcls, target in dangling:
    print(f"  {cur}.{fname} ({fcls}) -> {target}")
print("total dangling:", len(dangling))

want = {t.split(".")[-1].lower() for _, _, _, t in dangling}
print("\n--- migrations touching those models ---")
for app, name in props:
    for op in loader.disk_migrations[app, name].operations:
        mn = (getattr(op, "model_name", "") or "").lower()
        if mn in want:
            print(f"  {name}: {type(op).__name__}({getattr(op, 'model_name', '')})")
