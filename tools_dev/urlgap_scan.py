"""Report {% url '<name>' %} references the active URLconf cannot reverse,
split by whether the containing template is reachable from a view.

Reachability roots: any *.html path appearing as a string literal in the app's
Python files. The graph then follows {% extends %} / {% include %} /
{% ssi %} / render_to_string-style names transitively. Template comments
({# #} and {% comment %}) are stripped so commented-out links don't count.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "dalal_project.settings")

import django  # noqa: E402

django.setup()
from django.urls import get_resolver  # noqa: E402

APP_DIRS = ["properties", "dalal_project"]

resolver = get_resolver()
registered = set()
for key in resolver.reverse_dict.keys():
    if isinstance(key, str):
        registered.add(key)
registered.update(resolver.namespace_dict)

TEMPLATE_ROOT = os.path.join(ROOT, "templates")
templates = {}
for dirpath, dirnames, filenames in os.walk(TEMPLATE_ROOT):
    dirnames[:] = [d for d in dirnames if d != "node_modules"]
    for fn in filenames:
        if fn.endswith(".html"):
            rel = os.path.relpath(os.path.join(dirpath, fn), TEMPLATE_ROOT).replace("\\", "/")
            templates[rel] = os.path.join(dirpath, fn)

COMMENT_BLOCK = re.compile(r"\{%\s*comment\s*%\}.*?\{%\s*endcomment\s*%\}", re.S)
COMMENT_LINE = re.compile(r"\{#.*?#\}", re.S)
URL_RE = re.compile(r"\{%\s*url\s+['\"]([^'\"]+)['\"]")
CHILD_RE = re.compile(r"\{%\s*(?:extends|include|ssi)\s+['\"]([^'\"]+)['\"]")


def clean(text):
    return COMMENT_LINE.sub("", COMMENT_BLOCK.sub("", text))


bodies = {}
for rel, path in templates.items():
    try:
        bodies[rel] = clean(open(path, encoding="utf-8").read())
    except (OSError, UnicodeDecodeError):
        bodies[rel] = ""

roots = set()
for app in APP_DIRS:
    app_dir = os.path.join(ROOT, app)
    for dirpath, dirnames, filenames in os.walk(app_dir):
        dirnames[:] = [d for d in dirnames if d not in ("migrations", "__pycache__")]
        for fn in filenames:
            if not fn.endswith(".py"):
                continue
            try:
                src = open(os.path.join(dirpath, fn), encoding="utf-8").read()
            except (OSError, UnicodeDecodeError):
                continue
            for lit in re.findall(r"['\"]([\w\-./]+\.html)['\"]", src):
                norm = lit.replace("\\", "/").lstrip("/")
                if norm in templates:
                    roots.add(norm)
                else:
                    for rel in templates:
                        if rel.endswith("/" + norm):
                            roots.add(rel)

reachable = set()
queue = list(roots)
while queue:
    rel = queue.pop()
    if rel in reachable:
        continue
    reachable.add(rel)
    for child in CHILD_RE.findall(bodies.get(rel, "")):
        child = child.replace("\\", "/").lstrip("/")
        if child in templates:
            queue.append(child)
        else:
            for rel2 in templates:
                if rel2.endswith("/" + child):
                    queue.append(rel2)

hits = {}
for rel, text in bodies.items():
    for lineno, line in enumerate(text.splitlines(), 1):
        for name in URL_RE.findall(line):
            if name in registered or name.split(":")[0] in registered:
                continue
            hits.setdefault(name, []).append((rel, lineno, rel in reachable))

live = {k: v for k, v in hits.items() if any(h[2] for h in v)}
dead = {k: v for k, v in hits.items() if not any(h[2] for h in v)}

print("templates: {} (reachable from views: {}) | registered url names: {}".format(
    len(templates), len(reachable), len(registered)))
print("missing names in reachable templates: {} | only in unreachable templates: {}\n".format(
    len(live), len(dead)))
for label, group in (("REACHABLE (real breakage)", live), ("UNREACHABLE (orphan template)", dead)):
    print("=== {} ===".format(label))
    for name in sorted(group):
        locs = group[name]
        print("  {}".format(name))
        for rel, lineno, is_live in locs[:4]:
            print("      {}:{}{}".format(rel, lineno, "" if is_live else "  [orphan]"))
    print()
