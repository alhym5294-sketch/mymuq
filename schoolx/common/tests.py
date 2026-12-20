"""اختبارات الأساس: تقديم الواجهة، CSRF، فحص الصحة، إعدادات الإنتاج."""
import os
import re
import subprocess
import sys
from pathlib import Path

from django.conf import settings
from django.test import Client, TestCase

from schoolx.common import factories as f

BACKEND = Path(settings.BASE_DIR)
PASSWORD = 'Str0ng-Pass-2026'


def body_of(response):
    """نص الاستجابة سواء كان محتشياً أودفقاً من FileResponse."""
    raw = (b''.join(response.streaming_content) if response.streaming
           else response.content)
    return raw.decode('utf-8', 'replace')


class FrontendServingTests(TestCase):
    """الصفحات الأصلية تُقدَّم كما هي — بلا قوالب ولا إعادة كتابة للملفات."""

    def setUp(self):
        self.school = f.make_school()
        user = f.make_user(email='viewer@school.iq', school=self.school)
        f.grant(user, self.school, 'sx_students.view', 'academic.view')
        self.client.login(email='viewer@school.iq', password=PASSWORD)

    def test_dashboard_page_is_served(self):
        response = self.client.get('/dashboard.html')
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/html', response['Content-Type'])
        body = body_of(response)
        self.assertIn('data-i18n', body)
        self.assertIn('js/core/locale-ar.js', body)

    def test_css_and_js_assets_are_served(self):
        for path, token in (('/css/main.css', 'reset.css'),
                            ('/js/core/i18n.js', 'I18n')):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            self.assertIn(token, body_of(response)[:4000])

    def test_root_serves_index_for_a_session(self):
        """الجذر يقدّم index.html للمستخدم المسجّل، ويُعيد المجهول إلى صفحة الدخول."""
        self.assertEqual(self.client.get('/').status_code, 200)

    def test_path_traversal_is_blocked(self):
        for path in ('/../backend/requirements.txt', '/%2e%2e/backend/requirements.txt',
                     '/css/../../requirements.txt', '/../requirements.txt'):
            self.assertNotEqual(self.client.get(path).status_code, 200, path)

    def test_source_and_env_files_are_not_served(self):
        for path in ('/backend/config/settings/base.py', '/.env', '/backend/.env.example',
                     '/js/data/students.js.map', '/db.sqlite3'):
            response = self.client.get(path)
            self.assertIn(response.status_code, (404, 400, 403), path)
            if not response.streaming:
                self.assertNotIn(b'SECRET_KEY', response.content, path)

    def test_python_files_are_never_served_as_assets(self):
        response = self.client.get('/js/evil.py')
        self.assertEqual(response.status_code, 404)


class HealthAndSettingsTests(TestCase):
    def test_healthz_returns_ok(self):
        response = self.client.get('/healthz/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})

    def test_admin_is_not_anonymous_accessible(self):
        self.assertEqual(self.client.get('/admin/').status_code, 302)

    def test_login_page_is_served_without_hardcoded_credentials(self):
        body = body_of(self.client.get('/login.html'))
        self.assertIn('id="login-form"', body)
        self.assertIsNone(re.search(r'<input[^>]+type="password"[^>]+value=', body),
                          'حقل كلمة المرور يجب ألا يُحمّل بقيمة محفوظة في الصفحة')
        self.assertNotIn('Utils.storage.set', body)


class PageAccessTests(TestCase):
    """بوابة الصفحات على الخادم — المنع لا يتم بإخفاء الأزرار في المتصفح."""

    def setUp(self):
        self.school = f.make_school()
        self.client = Client(enforce_csrf_checks=False)

    def login_with(self, email, *codes, superuser=False):
        user = f.make_user(email=email, school=self.school)
        if superuser:
            user.is_superuser = True
            user.is_staff = True
            user.save(update_fields=['is_superuser', 'is_staff'])
        else:
            f.grant(user, self.school, *codes)
        self.client.login(email=email, password=PASSWORD)
        return user

    def test_anonymous_cannot_open_inner_pages(self):
        for path in ('/', '/dashboard.html', '/students.html', '/finance.html', '/roles.html'):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302, path)
            self.assertEqual(response['Location'], '/login.html', path)

    def test_public_pages_stay_open(self):
        for path in ('/login.html', '/forgot-password.html'):
            self.assertEqual(self.client.get(path).status_code, 200, path)

    def test_assets_are_public_for_the_login_page(self):
        self.assertEqual(self.client.get('/css/main.css').status_code, 200)
        self.assertEqual(self.client.get('/js/core/api.js').status_code, 200)

    def test_permitted_page_opens(self):
        self.login_with('page-students@school.iq', 'sx_students.view')
        self.assertEqual(self.client.get('/students.html').status_code, 200)

    def test_unpermitted_page_redirects_to_dashboard(self):
        self.login_with('page-clerk@school.iq', 'sx_students.view')
        response = self.client.get('/finance.html')
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/dashboard.html')
        self.assertEqual(self.client.get('/dashboard.html').status_code, 200)

    def test_superuser_opens_everything(self):
        self.login_with('page-root@school.iq', superuser=True)
        for path in ('/finance.html', '/roles.html', '/settings.html'):
            self.assertEqual(self.client.get(path).status_code, 200, path)

    def test_open_pages_need_only_a_session_and_gated_pages_fail_closed(self):
        """dashboard/index لأي جلسة مسجّلة؛ وكل صفحة داخلية أخرى تُطلب برمز
        صلاحية معلَن — غيابه أو نقصانه يعيد الزائر إلى اللوحة (fail-closed)."""
        self.login_with('page-any@school.iq', 'sx_students.view')
        self.assertEqual(self.client.get('/dashboard.html').status_code, 200)
        self.assertEqual(self.client.get('/index.html').status_code, 200)
        response = self.client.get('/activities.html')
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/dashboard.html')
        self.login_with('page-acts@school.iq', 'sx_comms.view')
        self.assertEqual(self.client.get('/activities.html').status_code, 200)


class CsrfEnforcementTests(TestCase):
    """حماية CSRF تُختبر بعميل يفرضها فعلاً — العميل الافتراضي في Django يتجاوزها.

    لقطات الاختبار تُثبت أن نقطة الدخول نفسها محمية، وأن الكتابة على /api/
    تُرفض بلا رمز صحيح مهما كانت البيانات سليمة.
    """

    def setUp(self):
        self.school = f.make_school()
        self.user = f.make_user(email='csrf@school.iq', school=self.school)
        f.grant(self.user, self.school, 'sx_students.view', 'sx_students.manage')
        self.client = Client(enforce_csrf_checks=True)
        self.payload = {'code': 'ST-CSRF', 'full_name': 'طالب اختبار',
                        'gender': 'M', 'birth_date': '2012-01-01'}

    def prime(self):
        """يأخذ رمز CSRF من النقطة العامة، كما تفعل الواجهة قبل أول كتابة."""
        response = self.client.get('/api/auth/csrf/')
        self.assertEqual(response.status_code, 200)
        return self.client.cookies['csrftoken'].value

    def login(self):
        token = self.prime()
        response = self.client.post('/api/auth/login/',
                                    {'email': 'csrf@school.iq', 'password': PASSWORD},
                                    content_type='application/json',
                                    HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 200, response.content)
        # login() يدوّر رمز CSRF، فيُقرأ الرمز الجديد لا القديم
        return self.client.cookies['csrftoken'].value

    def test_anonymous_can_prime_the_csrf_cookie(self):
        self.prime()

    def test_login_without_token_is_rejected(self):
        self.prime()
        response = self.client.post('/api/auth/login/',
                                    {'email': 'csrf@school.iq', 'password': PASSWORD},
                                    content_type='application/json')
        self.assertEqual(response.status_code, 403)

    def test_post_without_token_is_rejected(self):
        self.login()
        response = self.client.post('/api/students/', self.payload,
                                    content_type='application/json')
        self.assertEqual(response.status_code, 403)

    def test_post_with_wrong_token_is_rejected(self):
        self.login()
        response = self.client.post('/api/students/', self.payload,
                                    content_type='application/json',
                                    HTTP_X_CSRFTOKEN='not-a-real-token')
        self.assertEqual(response.status_code, 403)

    def test_post_with_token_is_accepted(self):
        token = self.login()
        response = self.client.post('/api/students/', self.payload,
                                    content_type='application/json',
                                    HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 201, response.content)



class TenancyIsolationTests(TestCase):
    """إثبات عملي أن بيانات مدرسة لا تظهر لأخرى حتى مع نفس الجلسة."""

    def setUp(self):
        from rest_framework.test import APIClient

        self.school_a = f.make_school(code='AAA')
        self.school_b = f.make_school(code='BBB')
        self.student_b = f.make_student(self.school_b, code='B-SECRET', full_name='طالب سري')
        self.client = APIClient()
        user = f.make_user(email='only-a@school.iq', school=self.school_a)
        f.grant(user, self.school_a, 'sx_students.view', 'sx_students.manage')
        self.client.post('/api/auth/login/', {'email': 'only-a@school.iq',
                                             'password': 'Str0ng-Pass-2026'}, format='json')

    def test_other_school_student_is_invisible(self):
        response = self.client.get('/api/students/?search=B-SECRET')
        self.assertEqual(response.data['count'], 0)
        self.assertNotIn('B-SECRET', str(response.data))

    def test_direct_detail_lookup_is_scoped(self):
        response = self.client.get(f"/api/students/{self.student_b.pk}/")
        self.assertEqual(response.status_code, 404)

    def test_superuser_can_switch_schools(self):
        root = f.make_user(email='root@platform.iq')
        root.is_superuser = True
        root.is_staff = True
        root.save(update_fields=['is_superuser', 'is_staff'])
        client = type(self.client)()
        client.post('/api/auth/login/', {'email': 'root@platform.iq',
                                        'password': 'Str0ng-Pass-2026'}, format='json')
        switched = client.post('/api/auth/school/', {'school_id': self.school_b.pk},
                               format='json')
        self.assertEqual(switched.status_code, 200)
        self.assertEqual(switched.data['activeSchool']['code'], 'BBB')


class SettingsProcessRunTests:
    """يشغّل `django.setup()` في عملية منفصلة ببيئة نظيفة بلا أسرار حقيقية."""

    settings_module = None

    def _run(self, env):
        """بيئة نظيفة: تُحذف المفتاحان ثم تُضاف قيم الاختبار فقط.

        الطرفية على ويندوز تفتح أنابيبها بترميز cp1252، ورسائل الأخطاء هنا
        بالعربية فينهار القراءة وتصبح `stderr` بقيمة None؛ لذلك يُفرض UTF-8
        في الابن وفي فك الترميز عند الأب، مع errors='replace' كاحتياط أخير.
        """
        environment = {k: v for k, v in os.environ.items()
                       if k not in ('SECRET_KEY', 'DATABASE_URL', 'DJANGO_SETTINGS_MODULE',
                                    'PYTHONIOENCODING')}
        environment.update(env)
        environment['PYTHONIOENCODING'] = 'utf-8'
        return subprocess.run([sys.executable, '-c',
                               'import django, os;'
                               f'os.environ["DJANGO_SETTINGS_MODULE"]="{self.settings_module}";'
                               'django.setup();print("OK")'],
                              cwd=str(BACKEND), env=environment,
                              capture_output=True, text=True, timeout=600,
                              encoding='utf-8', errors='replace')

    def _assert_failed_with(self, result, needle):
        """فشل العملية + ظهور السبب — بلا تمرير None لأن الترميز انهار."""
        self.assertIsNotNone(result.stderr, result.stdout)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(needle, result.stderr)


class ProductionSettingsTests(SettingsProcessRunTests, TestCase):
    """الإنتاج يرفض العمل بلا أسرار — يُختبر في عملية منفصلة بلا تلويث البيئة."""

    settings_module = 'config.settings.prod'

    def test_prod_requires_secret_key(self):
        self._assert_failed_with(self._run({'DATABASE_URL': 'postgres://u:p@h:5432/db'}),
                                 'SECRET_KEY')

    def test_prod_requires_database_url(self):
        self._assert_failed_with(self._run({'SECRET_KEY': 'test-secret-not-a-real-one'}),
                                 'DATABASE_URL')

    def test_prod_loads_when_secrets_are_present(self):
        result = self._run({'SECRET_KEY': 'x', 'DATABASE_URL': 'postgres://u:p@h:5432/db'})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('OK', result.stdout)


class DevSettingsDatabaseUrlTests(SettingsProcessRunTests, TestCase):
    """التطوير كان ينهار متى ضُبط DATABASE_URL: الدالة لم تصل مع `import *`."""

    settings_module = 'config.settings.dev'

    def test_dev_loads_with_database_url(self):
        result = self._run({'DATABASE_URL': 'postgres://u:p@h:5432/db'})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('OK', result.stdout)

    def test_dev_loads_without_database_url(self):
        result = self._run({'SECRET_KEY': 'x'})
        self.assertEqual(result.returncode, 0, result.stderr)


class DatabaseUrlParsingTests(TestCase):
    def test_railway_postgres_url_is_parsed(self):
        from config.settings.base import _database_from_url

        config = _database_from_url('postgres://user:pass@example.railway.internal:5432/railway')
        self.assertEqual(config['ENGINE'], 'django.db.backends.postgresql')
        self.assertEqual(config['NAME'], 'railway')
        self.assertEqual(config['USER'], 'user')
        self.assertEqual(config['PASSWORD'], 'pass')
        self.assertEqual(config['HOST'], 'example.railway.internal')
        self.assertEqual(config['PORT'], '5432')

    def test_postgresql_scheme_is_supported(self):
        from config.settings.base import _database_from_url

        self.assertEqual(_database_from_url('postgresql://u:p@h:6543/d')['PORT'], '6543')

    def test_unknown_scheme_raises(self):
        from config.settings.base import _database_from_url

        with self.assertRaises(ValueError):
            _database_from_url('mysql://u:p@h/d')
