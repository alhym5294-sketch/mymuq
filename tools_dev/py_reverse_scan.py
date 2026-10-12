"""Audit reverse()/redirect() names used in Python against the live URLconf.

Reports names that cannot be reversed, with the closest registered name and
the closest defined-but-unrouted view function, so each gap can be judged as
"route it", "rename it", or "dead code".
"""
import ast
import difflib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "dalal_project.settings")

import django  # noqa: E402

django.setup()
from django.urls import get_resolver  # noqa: E402

resolver = get_resolver()
registered = {k for k in resolver.reverse_dict.keys() if isinstance(k, str)}
registered.update(resolver.namespace_dict)

CALL_RE = re.compile(
    r"(?:redirect|reverse|reverse_lazy|get_success_url)\s*\(\s*['\"]([^'\"]+)['\"]")

view_defs = {}
for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, "properties")):
    dirnames[:] = [d for d in dirnames if d not in ("migrations", "__pycache__")]
    for fn in filenames:
        if not fn.endswith(".py"):
            continue
        path = os.path.join(dirpath, fn)
        try:
            tree = ast.parse(open(path, encoding="utf-8").read())
        except (SyntaxError, OSError, UnicodeDecodeError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                view_defs.setdefault(node.name, []).append(
                    "%s:%d" % (os.path.relpath(path, ROOT).replace("\\", "/"), node.lineno))

missing = {}
for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, "properties")):
    dirnames[:] = [d for d in dirnames if d not in ("migrations", "__pycache__")]
    for fn in sorted(filenames):
        if not fn.endswith(".py"):
            continue
        path = os.path.join(dirpath, fn)
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        try:
            lines = open(path, encoding="utf-8").read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for lineno, line in enumerate(lines, 1):
            if line.lstrip().startswith("#"):
                continue
            for name in CALL_RE.findall(line):
                if name in registered or name.split(":")[0] in registered:
                    continue
                missing.setdefault(name, []).append((rel, lineno, line.strip()))

print("registered names: {} | unresolvable names used in python: {}".format(
    len(registered), len(missing)))
for name in sorted(missing):
    locs = missing[name]
    near_url = difflib.get_close_matches(name, sorted(registered), n=3, cutoff=0.72)
    near_view = difflib.get_close_matches(name, sorted(view_defs), n=2, cutoff=0.72)
    defined = view_defs.get(name)
    print("\n{}  (x{})".format(name, len(locs)))
    if defined:
        print("   VIEW DEFINED BUT UNROUTED: " + ", ".join(defined))
    if near_url:
        print("   closest url names : " + ", ".join(near_url))
    if near_view and not defined:
        print("   closest view defs   : " + ", ".join(
            "{} -> {}".format(v, view_defs[v][0]) for v in near_view))
    for rel, lineno, src in locs[:3]:
        print("   {}:{}  {}".format(rel, lineno, src[:110]))
