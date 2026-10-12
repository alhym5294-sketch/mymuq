"""Render a model's fields from the migration history state as model source code.

Usage: python tools_dev/state_to_model_source.py Office [migration] [--diff]
Compares against the live model to report fields the code is missing.
"""
import os, re, sys, ast, io

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "dalal_project.settings")
import django
from django.db import connection
django.setup()

from django.db.migrations.loader import MigrationLoader
from django.db.models.deletion import CASCADE, SET_NULL, SET_DEFAULT, PROTECT, RESTRICT, DO_NOTHING
_DELETE = {CASCADE: 'models.CASCADE', SET_NULL: 'models.SET_NULL', SET_DEFAULT: 'models.SET_DEFAULT',
           PROTECT: 'models.PROTECT', RESTRICT: 'models.RESTRICT', DO_NOTHING: 'models.DO_NOTHING'}


def clean(text):
    for fn, name in _DELETE.items():
        text = re.sub(rf"<function {fn.__name__} at 0x[0-9a-fA-F]+>", name, text)
    text = re.sub(r"<class '([\w.]+)'>", r'\1', text)
    text = text.replace('django.db.models.fields.', 'models.')
    text = text.replace('django.db.models.fields.reverse_related.', 'models.')
    text = re.sub(r'\bdjango\.db\.models\.\w+\.(\w+)', r'models.\1', text)
    text = re.sub(r'\bdjango\.db\.models\.(\w+)', r'models.\1', text)
    return text


def render(at_model):
    out = []
    for f in list(at_model._meta.fields) + list(at_model._meta.many_to_many):
        _n, path, args, kwargs = f.deconstruct()
        parts = [clean(repr(a)) for a in args] + [f"{k}={clean(repr(v))}" for k, v in sorted(kwargs.items())]
        cls = path.split('.')[-1]
        out.append(f"    {f.name} = models.{cls}({', '.join(parts)})")
    return out


name = sys.argv[1]
at = sys.argv[2] if len(sys.argv) > 2 else None
loader = MigrationLoader(connection, ignore_no_migrations=True)
if at is None:
    at = max(n for n in loader.graph.nodes if n[0] == 'properties')
else:
    at = ('properties', at)
state = loader.project_state(at)
Model = state.apps.get_model('properties', name)
lines = render(Model)

if '--diff' in sys.argv:
    import importlib
    real = getattr(importlib.import_module('properties.models'), name)
    have = {f.name for f in real._meta.get_fields()}
    missing = [l for l in lines if l.strip().split(' = ')[0] not in have]
    print(f"# {name}: {len(lines)} fields in migration state, {len(missing)} missing from code")
    print('\n'.join(missing))
else:
    print(f"# {name} at {at}")
    print('\n'.join(lines))
