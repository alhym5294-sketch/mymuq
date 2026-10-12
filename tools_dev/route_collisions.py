"""Detect name/URL collisions between active routes and commented-out candidates."""
import os, re, sys, importlib, collections

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "dalal_project.settings")
import django
django.setup()

src = open("properties/urls.py", encoding="utf-8").read().splitlines()
active_pat = re.compile(r"^\s*(?:re-)?path\('([^']*)',.*?name='([^']+)'")
cand_pat = re.compile(r"#\s*path\('([^']*)',\s*([A-Za-z_]\w*)\.([A-Za-z_]\w*)[^)]*?name='([^']+)'")

active_names, active_urls = {}, {}
for line in src:
    if line.lstrip().startswith("#"):
        continue
    m = active_pat.match(line)
    if m:
        active_urls.setdefault(m.group(1), []).append(m.group(2))
        active_names.setdefault(m.group(2), []).append(m.group(1))

# names from included apps
for mod in ("simple_pages.urls",):
    try:
        um = importlib.import_module(mod)
        for p in getattr(um, "urlpatterns", []):
            if getattr(p, "name", None):
                active_names.setdefault(p.name, []).append("other:" + str(p.pattern))
    except Exception as e:
        print("skip", mod, e)

owners = {}
def has_attr(mod, attr):
    if mod not in owners:
        try:
            owners[mod] = importlib.import_module(f"properties.{mod}")
        except Exception:
            owners[mod] = None
    return owners[mod] is not None and hasattr(owners[mod], attr)

coll_name, coll_url, ok = [], [], []
for line in src:
    m = cand_pat.search(line)
    if not m:
        continue
    url, mod, attr, name = m.groups()
    if not has_attr(mod, attr):
        continue
    if name in active_names:
        coll_name.append((name, url, active_names[name]))
    elif url in active_urls:
        coll_url.append((url, name, active_urls[url]))
    else:
        ok.append((url, f"{mod}.{attr}", name))

print(f"re-enable safe: {len(ok)}  name-collisions: {len(coll_name)}  url-collisions: {len(coll_url)}")
print("\n-- NAME COLLISIONS --")
for n, u, a in coll_name:
    print(f"  {n:52s} cand={u:45s} active={a}")
print("\n-- URL COLLISIONS --")
for u, n, a in coll_url:
    print(f"  {u:50s} cand name={n} active={a}")
