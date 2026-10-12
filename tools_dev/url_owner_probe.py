"""Probe which view owns a set of concrete URLs. Used to detect route shadowing.

Usage: python manage.py shell -c ... OR python tools_dev/url_owner_probe.py > out.json
"""
import json
import os
import re
import sys
import uuid

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "dalal_project.settings")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import django  # noqa: E402

django.setup()

from django.urls import resolve  # noqa: E402
from django.urls.exceptions import Resolver404  # noqa: E402

SAMPLE = {
    "int": "1",
    "str": "abc",
    "slug": "abc",
    "uuid": str(uuid.uuid4()),
    "path": "a/b",
}


def concrete(pattern):
    def sub(m):
        kind = m.group(1).split(":")[0]
        return "{" + kind + "}"

    return re.sub(r"<([^>]+)>", sub, pattern)


def main():
    src = open("properties/urls.py", encoding="utf-8").read().splitlines()
    entry = re.compile(
        r"path\('([^']*)',\s*([A-Za-z_]\w*)\.([A-Za-z_]\w*)[^)]*name='([^']+)'" + r"\)")
    cache = {}

    def get(mod):
        if mod not in cache:
            try:
                cache[mod] = __import__("properties." + mod, fromlist=[mod])
            except Exception:
                cache[mod] = None
        return cache[mod]

    urls = []
    for line in src:
        s = line.strip()
        m = entry.search(s)
        if not m:
            continue
        if s.startswith("#"):
            mod = get(m.group(2))
            if mod is None or not hasattr(mod, m.group(3)):
                continue
        urls.append(m.group(1))

    out = {}
    for pat in sorted(set(urls)):
        url = "/" + concrete(pat).format(**SAMPLE)
        try:
            match = resolve(url)
            cb = getattr(match, "func", None) or getattr(match, "callback", None)
            owner = f"{getattr(cb, '__module__', '?')}.{getattr(cb, '__name__', '?')}"
            owner += f" [{match.view_name}]"
        except Resolver404:
            owner = "UNRESOLVED"
        out[url] = owner
    dest = sys.argv[1] if len(sys.argv) > 1 else "url_owners.json"
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(out, indent=1, sort_keys=True))
    sys.stderr.write(f"wrote {len(out)} urls to {dest}\n")


if __name__ == "__main__":
    main()
