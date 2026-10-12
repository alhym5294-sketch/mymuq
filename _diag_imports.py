import os, sys, pkgutil, importlib
sys.path.insert(0, os.getcwd())
os.environ.setdefault('DJANGO_SETTINGS_MODULE','dalal_project.settings')
import django; django.setup()
bad=[]
import properties
for m in pkgutil.iter_modules(properties.__path__):
    name='properties.'+m.name
    try: importlib.import_module(name)
    except Exception as e: bad.append((name, type(e).__name__, str(e)[:200]))
for sub in ['templatetags','management.commands']:
    try:
        pkg=importlib.import_module('properties.'+sub.replace('.','.'))
    except Exception as e:
        bad.append((sub,type(e).__name__,str(e)[:200])); continue
    import django.utils.module_loading as _
for mod in ['properties.templatetags','properties.management.commands']:
    try:
        p=pkgutil.iter_modules(importlib.import_module(mod).__path__)
    except Exception as e:
        bad.append((mod,type(e).__name__,str(e)[:200])); continue
    for m in p:
        n=mod+'.'+m.name
        try: importlib.import_module(n)
        except Exception as e: bad.append((n,type(e).__name__,str(e)[:200]))
print('=== IMPORT FAILURES:', len(bad))
for b in bad: print(' | '.join(b))
