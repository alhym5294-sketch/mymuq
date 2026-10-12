"""Un-comment urls.py routes whose view function is available again.

A route is enabled only when the module it references is bound in urls.py's
namespace (an active import, or a disabled import that now imports cleanly) and
the view attribute really exists there. Route names already used by an active
pattern are skipped so reverse() keeps resolving to the working one. Line
endings are preserved. Run without --apply to review.
"""
import argparse, ast, importlib, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "dalal_project.settings")
import django
django.setup()

CAND = re.compile(r"^(\s*)#\s*(?:re-)?path\(")
FIELD = re.compile(r"#\s*(?:(re-)?path)\(\s*'[^']*',\s*(?P<ref>\w+\.\w+)[^)]*?name='(?P<name>[^']+)'")
ACTIVE_NAME = re.compile(r"^\s*(?:re-)?path\(.*?name='([^']+)'")
COMMENTED = re.compile(r"^(\s*)#\s*(\S.*)$")

ap = argparse.ArgumentParser()
ap.add_argument('--apply', action='store_true')
args = ap.parse_args()

path = "properties/urls.py"
raw = open(path, "rb").read().decode("utf-8")
sep = "\r\n" if "\r\n" in raw else "\n"
lines = raw.split(sep)

cache = {}
def load(modpath):
    if modpath not in cache:
        try:
            cache[modpath] = importlib.import_module(modpath)
        except Exception:
            cache[modpath] = None
    return cache[modpath]


def binds(stmt):
    """root name -> dotted module path, for one import statement."""
    out = {}
    try:
        tree = ast.parse(stmt.strip())
    except SyntaxError:
        return out
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                root = a.asname or a.name.split(".")[0]
                out[root] = a.name
        elif isinstance(node, ast.ImportFrom):
            pkg = node.module or ""
            for a in node.names:
                if a.name == "*":
                    continue
                root = a.asname or a.name
                dotted = f"{pkg}.{a.name}" if pkg else a.name
                out[root] = dotted.lstrip(".")
    return out


def qualify(dotted):
    if dotted.startswith("properties."):
        return dotted
    if dotted.startswith("dalal_project."):
        return dotted
    return f"properties.{dotted}"


active_map, disabled_map = {}, {}
for i, raw_line in enumerate(lines):
    text = raw_line
    commented = False
    if raw_line.lstrip().startswith("#"):
        m = COMMENTED.match(raw_line)
        if not m:
            continue
        text, commented = m.group(2), True
        line = m.group(1) + text
    else:
        line = raw_line
    if not re.match(r"^\s*(from\s+\S+\s+)?import\s+.+$", line):
        continue
    for root, dotted in binds(text).items():
        if root in ("os", "re", "sys", "ast", "importlib"):
            continue
        if commented:
            disabled_map.setdefault(root, (i, line, dotted))
        else:
            active_map[root] = dotted

active_names = set()
for line in lines:
    if line.lstrip().startswith("#"):
        continue
    m = ACTIVE_NAME.match(line)
    if m:
        active_names.add(m.group(1))

enabled, missing, collision, unbound = [], [], [], []
restore_imports = {}

for i, line in enumerate(lines):
    if not CAND.match(line):
        continue
    m = FIELD.search(line)
    if not m:
        unbound.append((i + 1, "no <module>.<view> reference found"))
        continue
    ref, name = m.group("ref"), m.group("name")
    root, attr = ref.split(".")
    if root in active_map:
        mod = load(qualify(active_map[root]))
    elif root in disabled_map:
        idx, text, dotted = disabled_map[root]
        mod = load(qualify(dotted))
        if mod is None:
            unbound.append((i + 1, f"{root} ({qualify(dotted)}) still fails to import"))
            continue
        restore_imports[root] = (idx, text)
    else:
        unbound.append((i + 1, f"{root} is not imported in urls.py"))
        continue
    if mod is None or not hasattr(mod, attr):
        missing.append((i + 1, f"{root}.{attr}"))
        continue
    if name in active_names:
        collision.append((i + 1, name))
        continue
    indent = re.match(r"^(\s*)#\s*", line).group(1)
    lines[i] = indent + line.lstrip()[1:].lstrip()
    active_names.add(name)
    enabled.append((i + 1, f"{root}.{attr}", name))

for root, (idx, uncommented) in sorted(restore_imports.items(), key=lambda kv: kv[1][0]):
    if lines[idx].lstrip().startswith("#"):
        lines[idx] = uncommented
        print(f"  + import {root}")

print(f"enabled={len(enabled)} missing-view={len(missing)} name-collision={len(collision)} "
      f"unbound={len(unbound)}")
for n, reason in missing:
    print(f"  missing view  line {n}: {reason}")
for n, reason in unbound:
    print(f"  unbound       line {n}: {reason}")
for n, name in collision:
    print(f"  collision     line {n}: {name}")

if args.apply:
    open(path, "wb").write(sep.join(lines).encode("utf-8"))
    print("written")
else:
    print("dry run — use --apply")
