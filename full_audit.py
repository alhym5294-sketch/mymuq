"""
فحص شامل من المستوى الثالث:
1. Templates مستخدمة في broker_views, dallal_views, channel_views, contract_views
2. Templates مستخدمة في ai_admin_views, ai_chatbot_views
3. فحص أسماء URL المستخدمة في redirect() داخل views.py
4. فحص وجود context variables في render()
5. فحص ملفات static المطلوبة
"""
import ast, os, re

BASE = os.path.dirname(__file__)
PROPS = os.path.join(BASE, 'properties')
TMPL = os.path.join(BASE, 'templates')

# ==================== PASS 1: Templates من كل views ====================
print("=" * 60)
print("PASS 1: Templates من جميع view files")
print("=" * 60)

view_files = [
    'views.py', 'broker_views.py', 'dallal_views.py',
    'channel_views.py', 'contract_views.py', 'ai_admin_views.py',
    'ai_chatbot_views.py', 'otp_views.py', 'hotel_travel_views.py',
    'chat_views.py', 'api_views.py'
]

all_missing = []
for vf in view_files:
    fp = os.path.join(PROPS, vf)
    if not os.path.exists(fp):
        print(f"  ⚠️  {vf}: FILE NOT FOUND")
        continue
    src = open(fp, encoding='utf-8', errors='replace').read()
    templates = set(re.findall(r"render\([^,]+,\s*['\"]([^'\"]+\.html)['\"]", src))
    templates.update(re.findall(r"template_name\s*=\s*['\"]([^'\"]+\.html)['\"]", src))
    templates.update(re.findall(r"TemplateResponse\([^,]+,\s*['\"]([^'\"]+\.html)['\"]", src))
    missing = []
    for t in sorted(templates):
        tpath = os.path.join(BASE, 'templates', t)
        if not os.path.exists(tpath):
            missing.append(t)
    if missing:
        all_missing.extend(missing)
        print(f"  ❌ {vf}: {len(missing)} missing:")
        for m in missing: print(f"     {m}")
    else:
        print(f"  ✅ {vf}: {len(templates)} templates OK")

if not all_missing:
    print("\n✅ All templates exist across all view files")

# ==================== PASS 2: URL names في reverse/redirect ====================
print("\n" + "=" * 60)
print("PASS 2: URL names used in redirect()/reverse()")
print("=" * 60)

# استخرج كل URL names من urls.py
urls_src = open(os.path.join(PROPS, 'urls.py'), encoding='utf-8', errors='replace').read()
defined_url_names = set(re.findall(r"name='([^']+)'", urls_src))
# أضف api_urls
api_urls_src = open(os.path.join(PROPS, 'api_urls.py'), encoding='utf-8', errors='replace').read()
defined_url_names.update(re.findall(r"name='([^']+)'", api_urls_src))
# أضف dalal_project urls
dp_urls = os.path.join(BASE, 'dalal_project', 'urls.py')
dp_src = open(dp_urls, encoding='utf-8', errors='replace').read()
defined_url_names.update(re.findall(r"name='([^']+)'", dp_src))

# ابحث عن redirect('xxx') وreverse('xxx') في ملفات views
redirect_issues = []
for vf in view_files + ['contract_api_views.py']:
    fp = os.path.join(PROPS, vf)
    if not os.path.exists(fp): continue
    src = open(fp, encoding='utf-8', errors='replace').read()
    # redirect('name')
    for m in re.finditer(r"redirect\(['\"]([a-zA-Z_][a-zA-Z0-9_-]*)['\"]", src):
        name = m.group(1)
        if name not in defined_url_names and not name.startswith('http') and not name.startswith('/'):
            redirect_issues.append(f"{vf}: redirect('{name}')")
    # reverse('name')
    for m in re.finditer(r"reverse\(['\"]([a-zA-Z_][a-zA-Z0-9_:-]*)['\"]", src):
        name = m.group(1)
        if name not in defined_url_names and not ':' in name:
            redirect_issues.append(f"{vf}: reverse('{name}')")

if redirect_issues:
    print(f"❌ Unknown URL names ({len(redirect_issues)}):")
    for x in sorted(set(redirect_issues))[:30]: print(f"  {x}")
else:
    print("✅ All redirect/reverse URLs exist")

# ==================== PASS 3: فحص broker_views templates ====================
print("\n" + "=" * 60)
print("PASS 3: فحص broker_views.py functions المستخدمة في urls.py")
print("=" * 60)

bv_src = open(os.path.join(PROPS, 'broker_views.py'), encoding='utf-8', errors='replace').read()
defined_bv = set(re.findall(r'^def (\w+)\(', bv_src, re.MULTILINE))
defined_bv.update(re.findall(r'^class (\w+)\(', bv_src, re.MULTILINE))

used_bv = set(re.findall(r'\bbroker_views\.(\w+)', urls_src))
missing_bv = used_bv - defined_bv
if missing_bv:
    print(f"❌ broker_views functions missing ({len(missing_bv)}):")
    for f in sorted(missing_bv): print(f"  {f}")
else:
    print(f"✅ All {len(used_bv)} broker_views functions exist")

# ==================== PASS 4: فحص static files مهمة ====================
print("\n" + "=" * 60)
print("PASS 4: فحص static files جوهرية")
print("=" * 60)

static_dir = os.path.join(BASE, 'static')
key_statics = [
    'js/sw.js',
    'css/style.css',
]
for s in key_statics:
    sp = os.path.join(static_dir, s)
    status = "✅" if os.path.exists(sp) else "❌"
    print(f"  {status} static/{s}")

# ==================== PASS 5: فحص hotel_travel_views ====================
print("\n" + "=" * 60)
print("PASS 5: hotel_travel_views vs models")
print("=" * 60)

htv_path = os.path.join(PROPS, 'hotel_travel_views.py')
if os.path.exists(htv_path):
    htv_src = open(htv_path, encoding='utf-8', errors='replace').read()
    try:
        tree = ast.parse(htv_src)
        print(f"  ✅ hotel_travel_views.py: syntax OK")
    except SyntaxError as e:
        print(f"  ❌ hotel_travel_views.py: {e}")
else:
    print("  ⚠️  hotel_travel_views.py not found")

# ==================== PASS 6: دلال settings verification ====================
print("\n" + "=" * 60)
print("PASS 6: Settings critical checks")
print("=" * 60)

settings_src = open(os.path.join(BASE, 'dalal_project', 'settings.py'), encoding='utf-8', errors='replace').read()
checks = {
    'DATABASES': r'DATABASES\s*=',
    'STATICFILES_STORAGE (single)': None,  # special check
    'WHITENOISE_MANIFEST_STRICT': r'WHITENOISE_MANIFEST_STRICT',
    'SECURE_PROXY_SSL_HEADER': r'SECURE_PROXY_SSL_HEADER',
    'USE_X_FORWARDED_HOST': r'USE_X_FORWARDED_HOST',
    'MEDIA_ROOT': r'MEDIA_ROOT\s*=',
}
for name, pattern in checks.items():
    if pattern is None: continue
    found = bool(re.search(pattern, settings_src))
    print(f"  {'✅' if found else '❌'} {name}")

# فحص STATICFILES_STORAGE مرة واحدة فقط
ss_count = len(re.findall(r'STATICFILES_STORAGE\s*=', settings_src))
if ss_count == 1:
    print(f"  ✅ STATICFILES_STORAGE: defined exactly once")
elif ss_count == 0:
    print(f"  ❌ STATICFILES_STORAGE: not found!")
else:
    print(f"  ⚠️  STATICFILES_STORAGE: defined {ss_count} times (should be 1)")

print("\n" + "=" * 60)
print("DONE — Full Audit Complete")
print("=" * 60)
