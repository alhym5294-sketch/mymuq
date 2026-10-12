import os, sys, re, glob
sys.path.insert(0, os.getcwd())
os.environ.setdefault('DJANGO_SETTINGS_MODULE','dalal_project.settings')
import django; django.setup()
from django.template.loader import get_template
from django.urls import reverse, NoReverseMatch
from django.conf import settings

# 1) missing templates referenced in python
refs=set()
for py in glob.glob('properties/**/*.py', recursive=True)+glob.glob('simple_pages/**/*.py', recursive=True):
    try: src=open(py, encoding='utf-8').read()
    except Exception: continue
    for mm in re.finditer(r"""(?:render|get_template|render_to_string)\s*\(\s*[^,]{0,80}?['"]([\w./\-]+\.html)['"]""", src, re.S):
        refs.add((mm.group(1), py))
miss=[]
for t,py in sorted(refs):
    try: get_template(t)
    except Exception: miss.append((t,py))
print('=== MISSING TEMPLATES (from python):', len(miss))
for t,py in miss: print('  ', t, '<-', py)

# 2) url names referenced in templates
names=set()
tpl_files=[]
for d in ['templates','properties','simple_pages']:
    tpl_files += glob.glob(d+'/**/*.html', recursive=True)
for f in tpl_files:
    try: src=open(f, encoding='utf-8').read()
    except Exception: continue
    for mm in re.finditer(r"""{%\s*url\s+['"]([\w:\-]+)['"]""", src):
        names.add((mm.group(1), f))
bad=[]
for n,f in sorted(names):
    try: reverse(n)
    except NoReverseMatch: bad.append((n,f))
    except Exception as e: bad.append((n,f+' ['+type(e).__name__+']'))
print('=== BAD URL NAMES (from templates):', len(bad))
for n,f in bad: print('  ', n, 'in', f)
print('=== total templates scanned:', len(tpl_files), ' unique url names:', len(names))
