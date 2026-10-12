"""Report commented-out urls.py routes whose view function now exists."""
import os, re, importlib, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "dalal_project.settings")
import django
django.setup()

src = open("properties/urls.py", encoding="utf-8").read().splitlines()
pat = re.compile(r"#\s*path\('([^']*)',\s*([A-Za-z_]\w*)\.([A-Za-z_]\w*)[^)]*?name='([^']+)'")
mod_cache = {}
ready, missing = [], []
for line in src:
    m = pat.search(line)
    if not m:
        continue
    url, mod, attr, name = m.group(1), m.group(2), m.group(3), m.group(4)
    if mod not in mod_cache:
        try:
            mod_cache[mod] = importlib.import_module(f"properties.{mod}")
        except Exception as e:
            mod_cache[mod] = None
            print(f"MODULE IMPORT FAILED: properties.{mod}: {e}")
    owner = mod_cache[mod]
    item = (url, f"{mod}.{attr}", name)
    (ready if owner is not None and hasattr(owner, attr) else missing).append(item)

print(f"\nDisabled routes: {len(ready) + len(missing)}")
print(f"  view exists now (re-enable candidates): {len(ready)}")
print(f"  view still missing:                     {len(missing)}")
print("\n-- STILL MISSING --")
for url, owner, name in missing:
    print(f"  {owner:55s} {url}")
