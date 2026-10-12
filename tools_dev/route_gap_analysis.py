"""Map template {% url %} names that have no route to a view function + args.

Reports, for each unregistered name: which properties module defines a function of
that exact name (with its signature), and how the templates call the name (the
arguments passed), so a route can be written with matching converters.
"""
import ast, collections, importlib, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "dalal_project.settings")
import django
django.setup()
from django.urls import get_resolver

DEAD = {"hotel_travel_models", "user_dashboard_models", "views_minimal",
        "push_notifications_examples"}

URL_RE = re.compile(r"{%\s*url\s+['\"]([\w.\-:]+)['\"]([^%]*)%}")
registered = set()
def walk(pats):
    for p in pats:
        if getattr(p, "name", None):
            registered.add(p.name)
        if hasattr(p, "url_patterns"):
            walk(p.url_patterns)
walk(get_resolver().url_patterns)

# 1. all {% url %} usages from templates
usages = collections.defaultdict(list)
for root, dirs, files in os.walk("templates"):
    dirs[:] = [d for d in dirs if d not in ("node_modules", ".git")]
    for f in files:
        if not f.endswith(".html"):
            continue
        path = os.path.join(root, f).replace("\\", "/")
        text = open(path, encoding="utf-8", errors="replace").read()
        for name, rest in URL_RE.findall(text):
            if name in registered:
                continue
            args = [a.strip() for a in rest.strip().split() if a.strip()]
            asvar = [a for a in args if a.startswith("as ")]
            positional = [a for a in args if " " not in a and not a.startswith(("as", "as="))]
            usages[name].append((path, positional, asvar))

# 2. index of top-level functions per live properties module
sig_re = re.compile(r"^def (\w+)\((.*)\)", re.M)
functions = {}
for fname in sorted(os.listdir("properties")):
    if not fname.endswith(".py"):
        continue
    mod = fname[:-3]
    if mod in ("migrations", "__init__") or mod in DEAD:
        continue
    src = open(os.path.join("properties", fname), encoding="utf-8", errors="replace").read()
    for m in sig_re.finditer(src):
        functions.setdefault(m.group(1), []).append((mod, m.group(2)))

print(f"unregistered names referenced by templates: {len(usages)}\n")
for name in sorted(usages):
    uses = usages[name]
    argshapes = sorted({tuple(u[1]) for u in uses})
    hit = functions.get(name, [])
    print(f"### {name}")
    print(f"    templates: {sorted({u[0] for u in uses})[:4]} ({len(uses)} refs)")
    print(f"    args passed: {argshapes}")
    if hit:
        for mod, sig in hit:
            print(f"    view: properties/{mod}.py -> def {name}({sig})")
    else:
        print("    view: NOT FOUND")
