"""Report {% url 'name' %} references in templates whose name is not registered."""
import collections, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "dalal_project.settings")
import django; django.setup()
from django.urls import get_resolver, NoReverseMatch, reverse

URL_RE = re.compile(r"{%\s*url\s+['\"]([\w.\-:]+)['\"]")
resolver = get_resolver()

# Collect every declared name (last-registered wins for reverse()).
names = set()
def walk(patterns, prefixes=()):
    for p in patterns:
        if getattr(p, "app_name", None) or getattr(p, "namespace", None):
            sub = getattr(p, "url_patterns", [])
            walk(sub, prefixes + (p.namespace or p.app_name,))
            if getattr(p, "namespace", None):
                for n in list(names):
                    pass
            for n in _collect_names(p):
                names.add(f"{p.namespace}:{n}"); names.add(n)
        elif hasattr(p, "url_patterns"):
            walk(p.url_patterns, prefixes)
        elif getattr(p, "name", None):
            names.add(p.name)

def _collect_names(p):
    out=[]
    for q in getattr(p, "url_patterns", []):
        if getattr(q, "name", None): out.append(q.name)
        if hasattr(q, "url_patterns"): out.extend(_collect_names(q))
    return out
walk(resolver.url_patterns)

missing = collections.Counter()
for root, dirs, files in os.walk("templates"):
    dirs[:] = [d for d in dirs if d not in ("node_modules", ".git")]
    for f in files:
        if not f.endswith((".html", ".txt")): continue
        path = os.path.join(root, f)
        try: text = open(path, encoding="utf-8").read()
        except UnicodeDecodeError: continue
        for name in URL_RE.findall(text):
            if name in names or (":" in name and name.split(":")[-1] in names):
                continue
            missing[name] += 1
            print(f"{path}: {name}")
print(f"missing_url_names={len(missing)} references={sum(missing.values())}")
