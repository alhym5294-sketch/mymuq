"""For every unregistered {% url %} name used in templates, list the closest
registered URL names and the closest defined-but-unrouted view functions."""
import ast
import difflib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

MISSING = [
    "admin_broker_subscriptions", "admin_chat", "channels", "crm_contact_create",
    "discover", "hotel_detail", "message_create", "office_detail", "office_posts",
    "office_search", "paper_document_upload", "payment_create", "property_booking",
    "property_create", "property_negotiation", "property_offer",
    "property_outside_create", "renewal_request", "service_detail", "settings",
    "social:begin", "social:disconnect", "super_admin_alert_detail",
    "super_admin_moderate_content", "task_create", "toggle_advertisement_status",
    "track_tour_interaction",
]

NAME_RE = re.compile(r"name=['\"]([^'\"]+)['\"]")
url_names = set()
for rel in ("properties/urls.py", "dalal_project/urls.py"):
    p = os.path.join(ROOT, rel)
    if os.path.exists(p):
        url_names.update(NAME_RE.findall(open(p, encoding="utf-8").read()))

view_defs = {}
pkg = os.path.join(ROOT, "properties")
for fn in sorted(os.listdir(pkg)):
    if not fn.endswith(".py") or fn in ("urls.py", "settings.py"):
        continue
    src = open(os.path.join(pkg, fn), encoding="utf-8", errors="replace").read()
    try:
        tree = ast.parse(src)
    except SyntaxError:
        continue
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            view_defs.setdefault(node.name, []).append((fn, node.lineno))

routed = {n for n, mod in [(n, None) for n in url_names]}
print("registered url names:", len(url_names), "| defined functions:", len(view_defs))

for name in MISSING:
    key = name.replace(":", "_")
    cand_names = difflib.get_close_matches(name, sorted(url_names), n=6, cutoff=0.55)
    cand_funcs = difflib.get_close_matches(key, sorted(view_defs), n=4, cutoff=0.6)
    exact = key in view_defs
    print(f"\n### {name}")
    print(f"  nearest url names: {cand_names}")
    if exact:
        print(f"  EXACT view exists: {view_defs[key]}")
    elif cand_funcs:
        for f in cand_funcs:
            print(f"  near view: {f} -> {view_defs[f][0]}")
