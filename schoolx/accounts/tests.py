"""اختبارات المصادقة والجلسة والصلاحيات على الخادم."""
from django.test import TestCase
from rest_framework.test import APIClient

from schoolx.accounts.models import Membership, Role
from schoolx.common import factories as f


class AuthEndpointTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.role = f.make_role(permissions=('sx_students.view',))
        self.user = f.make_user(email='registrar@school.iq', school=self.school, role=self.role)

    def test_login_with_correct_password_creates_session(self):
        response = self.client.post('/api/auth/login/',
                                    {'email': 'registrar@school.iq',
                                     'password': 'Str0ng-Pass-2026'}, format='json')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.data['user']['email'], 'registrar@school.iq')
        self.assertEqual(response.data['activeSchool']['code'], 'RAWBA')
        self.assertEqual(response.data['permissions'], ['sx_students.view'])

    def test_login_rejects_wrong_password(self):
        response = self.client.post('/api/auth/login/',
                                    {'email': 'registrar@school.iq', 'password': 'wrong-one-123'},
                                    format='json')
        self.assertEqual(response.status_code, 400)
        self.assertNotIn('user', getattr(response, 'data', {}))

    def test_login_rejects_unknown_email(self):
        response = self.client.post('/api/auth/login/',
                                    {'email': 'nobody@school.iq', 'password': 'Str0ng-Pass-2026'},
                                    format='json')
        self.assertEqual(response.status_code, 400)

    def test_login_rejects_inactive_user(self):
        self.user.is_active = False
        self.user.save(update_fields=['is_active'])
        response = self.client.post('/api/auth/login/',
                                    {'email': 'registrar@school.iq', 'password': 'Str0ng-Pass-2026'},
                                    format='json')
        self.assertEqual(response.status_code, 400)

    def test_session_requires_authentication(self):
        # DRF مع SessionAuthentication يعيد 403 لغير المسجّلين (لاchallenge 401)
        self.assertEqual(self.client.get('/api/auth/session/').status_code, 403)

    def test_logout_destroys_session(self):
        self.client.post('/api/auth/login/',
                         {'email': 'registrar@school.iq', 'password': 'Str0ng-Pass-2026'},
                         format='json')
        self.assertEqual(self.client.post('/api/auth/logout/', {}, format='json').status_code, 200)
        self.assertEqual(self.client.get('/api/auth/session/').status_code, 403)

    def test_password_is_never_stored_in_plaintext(self):
        from django.contrib.auth.hashers import get_hasher

        self.assertNotEqual(self.user.password, 'Str0ng-Pass-2026')
        scheme = self.user.password.split('$')[0]
        self.assertIsNotNone(get_hasher(scheme))


class SchoolSwitchTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.school_a = f.make_school(code='A111')
        self.school_b = f.make_school(code='B222')
        self.user = f.make_user(email='multi@school.iq', school=self.school_a)
        self.client.post('/api/auth/login/',
                         {'email': 'multi@school.iq', 'password': 'Str0ng-Pass-2026'},
                         format='json')

    def test_can_switch_only_to_schools_with_active_membership(self):
        self.assertEqual(self.client.post('/api/auth/school/',
                                          {'school_id': self.school_b.pk},
                                          format='json').status_code, 400)

    def test_switch_succeeds_after_membership_is_granted(self):
        f.make_membership(self.user, self.school_b)
        response = self.client.post('/api/auth/school/', {'school_id': self.school_b.pk},
                                    format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['activeSchool']['code'], 'B222')

    def test_deactivated_membership_cannot_select_school(self):
        membership = f.make_membership(self.user, self.school_b)
        membership.is_active = False
        membership.save(update_fields=['is_active'])
        self.assertEqual(self.client.post('/api/auth/school/', {'school_id': self.school_b.pk},
                                         format='json').status_code, 400)


class ScopedPermissionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.other_school = f.make_school(code='OTHER')
        self.year = f.make_year(self.school)
        self.classroom = f.make_class(self.school)

    def login_with(self, email, *codes, school=None):
        user = f.make_user(email=email, school=school or self.school)
        if codes:
            f.grant(user, school or self.school, *codes)
        self.client.post('/api/auth/login/', {'email': email, 'password': 'Str0ng-Pass-2026'},
                         format='json')
        return user

    def test_unauthenticated_cannot_list_students(self):
        """معاينة بلا جلسة تُرفض — DRF يعيد 403 مع SessionAuthentication لا 401."""
        self.assertEqual(self.client.get('/api/students/').status_code, 403)

    def test_session_view_requires_authentication(self):
        self.assertEqual(self.client.get('/api/auth/session/').status_code, 403)

    def test_view_permission_allows_read(self):
        self.login_with('view@school.iq', 'sx_students.view')
        f.make_student(self.school)
        response = self.client.get('/api/students/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)

    def test_view_permission_denies_write(self):
        self.login_with('view2@school.iq', 'sx_students.view')
        response = self.client.post('/api/students/',
                                    {'code': 'ST-1', 'full_name': 'طالب', 'gender': 'M',
                                     'birth_date': '2012-01-01'}, format='json')
        self.assertEqual(response.status_code, 403, response.content)

    def test_manage_permission_allows_write(self):
        self.login_with('mgr@school.iq', 'sx_students.view', 'sx_students.manage')
        response = self.client.post('/api/students/',
                                    {'code': 'ST-1', 'full_name': 'طالب تجريبي', 'gender': 'M',
                                     'birth_date': '2012-01-01'}, format='json')
        self.assertEqual(response.status_code, 201, response.content)

    def test_membership_in_other_school_blocks_access_to_this_school_data(self):
        """لا ينتقل مستخدم مدرسة إلى بيانات مدرسة أخرى بإرسال معرّف المدرسة."""
        outsider = f.make_user(email='outsider@other.iq', school=self.other_school)
        self.client.post('/api/auth/login/', {'email': 'outsider@other.iq',
                                             'password': 'Str0ng-Pass-2026'}, format='json')
        f.make_student(self.school, code='PRIV-1')
        response = self.client.get('/api/students/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 0,
                         'الجلسة انتقلت إلى مدرسة المستخدم، لا إلى مدرسة الهدف')
        self.assertNotIn('PRIV-1', str(response.content))

    def test_finance_records_need_finance_permission(self):
        from schoolx.hr.models import PayrollRun

        PayrollRun.objects.create(school=self.school, period='2025-07-01')
        self.login_with('nofin@school.iq', 'sx_hr.view')
        self.assertEqual(self.client.get('/api/payroll-runs/').status_code, 403)

        self.login_with('fin@school.iq', 'sx_finance.view')
        response = self.client.get('/api/payroll-runs/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)

    def test_data_endpoints_are_not_publicly_resolvable(self):
        """لا تُفتح مسارات بيانات لم تُنفَّذ بعد — 404 لا قائمة فارغة تُوحِي بالنجاح.

        health-records صار مُنفَّذاً ومُسجَّلاً، فالفحص على مسار حقيقي غير
        موجود: المسارات المنفَّذة تُعيد 403 لمن بلا صلاحية، لا 404.
        """
        self.login_with('nobody@school.iq', 'sx_students.view')
        self.assertEqual(self.client.get('/api/not-an-endpoint/').status_code, 404)
        self.assertEqual(self.client.get('/api/health-records/').status_code, 403)


class RoleAdminTests(TestCase):
    """قوالب الأدوار على مستوى المنصة: الكتابة للمدير العام فقط، والصلاحيات مقيدة بالكتالوج."""

    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.admin = f.make_user(email='admin@school.iq', school=self.school)
        f.grant(self.admin, self.school, 'roles.view', 'roles.manage', 'users.view',
                'users.manage')
        self.root = f.make_user(email='root@platform.iq')
        self.root.is_superuser = True
        self.root.is_staff = True
        self.root.save(update_fields=['is_superuser', 'is_staff'])

    def login(self, email='admin@school.iq'):
        self.client.post('/api/auth/login/', {'email': email,
                                             'password': 'Str0ng-Pass-2026'}, format='json')

    def login_root(self):
        """المدير العام يعمل داخل مدرسة نشطة: التبديل مطلوب قبل أي كتابة محجوبة به."""
        self.login('root@platform.iq')
        self.client.post('/api/auth/school/', {'school_id': self.school.pk}, format='json')

    def test_school_roles_manager_cannot_create_role(self):
        """الدور قالب مشترك بين المدارس؛ مدرسة وحدها لا تعيد رسمه."""
        self.login()
        response = self.client.post('/api/roles/', {'code': 'librarian', 'name': 'أمين المكتبة',
                                                   'permissions': ['library.view']},
                                    format='json')
        self.assertEqual(response.status_code, 403, response.content)

    def test_school_roles_manager_cannot_delete_role(self):
        self.login()
        role = f.make_role(code='deleteme', name='دور للحذف')
        self.assertEqual(self.client.delete(f'/api/roles/{role.pk}/').status_code, 403)
        self.assertTrue(Role.objects.filter(pk=role.pk).exists())

    def test_superuser_creates_role_with_catalogued_permissions(self):
        self.login_root()
        response = self.client.post('/api/roles/', {'code': 'librarian', 'name': 'أمين المكتبة',
                                                   'permissions': ['library.view']},
                                    format='json')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.data['permissions'], ['library.view'])

    def test_unknown_permission_code_is_rejected(self):
        self.login_root()
        response = self.client.post('/api/roles/', {'code': 'sneaky', 'name': 'دور مريض',
                                                   'permissions': ['sx_students.manage', '*']},
                                    format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('permissions', response.data)

    def test_wildcard_role_grant_does_not_escalate(self):
        """'*' لم تعد علامة مرور — المدير العام وحده يملك كل شيء."""
        self.login('root@platform.iq')
        role = f.make_role(code='widely', name='دور بنجمة', permissions=['*'])
        member = f.make_user(email='wild@school.iq')
        f.make_membership(member, self.school, role)
        self.assertFalse(member.can(self.school, 'sx_finance.manage'))

    def test_role_with_memberships_is_deactivated_not_deleted(self):
        self.login_root()
        role = f.make_role(code='keepme', name='دور محفوظ')
        f.make_membership(f.make_user(email='m@school.iq'), self.school, role)
        self.assertEqual(self.client.delete(f'/api/roles/{role.pk}/').status_code, 204)
        role.refresh_from_db()
        self.assertFalse(role.is_active)

    def test_membership_unique_per_user_and_school(self):
        self.login()
        user = f.make_user(email='once@school.iq')
        payload = {'user': user.pk, 'role': Role.objects.first().pk, 'is_active': True}
        self.assertEqual(self.client.post('/api/memberships/', payload, format='json').status_code,
                         201)
        self.assertEqual(self.client.post('/api/memberships/', payload, format='json').status_code,
                         400)


class LoginThrottleTests(TestCase):
    """حدّ محاولات تسجيل الدخول على الخادم — الواجهة وحدها لا تردع الهجمات.

    THROTTLE_RATES تُلتقط من الإعدادات وقت استيراد DRF، لذا يُرقّع атриبيوت
    الفئة مباشرة بدل self.settings الذي لا يبلغها.
    """

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.client = APIClient()
        self.school = f.make_school()
        f.make_user(email='throttle@school.iq', school=self.school)

    def tearDown(self):
        from django.core.cache import cache
        cache.clear()

    def attempt(self, address='203.0.113.9', password='wrong-password'):
        return self.client.post('/api/auth/login/',
                                {'email': 'throttle@school.iq', 'password': password},
                                format='json', REMOTE_ADDR=address).status_code

    def test_repeated_failed_logins_are_throttled(self):
        from unittest import mock
        from rest_framework.throttling import ScopedRateThrottle
        with mock.patch.object(ScopedRateThrottle, 'THROTTLE_RATES', {'login': '3/min'}):
            statuses = [self.attempt() for _ in range(5)]
        self.assertEqual(statuses[:3], [400, 400, 400])
        self.assertEqual(statuses[3], 429, statuses)
        self.assertEqual(statuses[4], 429, statuses)

    def test_throttle_is_per_client_address(self):
        from unittest import mock
        from rest_framework.throttling import ScopedRateThrottle
        with mock.patch.object(ScopedRateThrottle, 'THROTTLE_RATES', {'login': '2/min'}):
            self.attempt('203.0.113.10')
            self.attempt('203.0.113.10')
            blocked = self.attempt('203.0.113.10')
            other = self.attempt('198.51.100.4')
        self.assertEqual(blocked, 429)
        self.assertEqual(other, 400)


class ChangePasswordTests(TestCase):
    """تغيير كلمة المرور الذاتية — الفحص على الخادم، والجلسة تبقى صالحة."""

    OLD = 'Str0ng-Pass-2026'
    NEW = 'An0ther-Pass-2027'

    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.user = f.make_user(email='changer@school.iq', school=self.school)
        self.client.post('/api/auth/login/',
                         {'email': 'changer@school.iq', 'password': self.OLD}, format='json')

    def change(self, old, new):
        return self.client.post('/api/auth/change-password/',
                                {'old_password': old, 'new_password': new}, format='json')

    def test_change_requires_login(self):
        self.client.post('/api/auth/logout/', {}, format='json')
        self.assertEqual(self.change(self.OLD, self.NEW).status_code, 403)

    def test_wrong_old_password_is_rejected_and_password_unchanged(self):
        response = self.change('not-the-old-pass', self.NEW)
        self.assertEqual(response.status_code, 400, response.content)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(self.OLD))

    def test_same_as_current_password_is_rejected(self):
        self.assertEqual(self.change(self.OLD, self.OLD).status_code, 400)

    def test_weak_new_password_is_rejected(self):
        self.assertEqual(self.change(self.OLD, '1234567890').status_code, 400)

    def test_success_changes_hash_keeps_session_and_new_password_logs_in(self):
        response = self.change(self.OLD, self.NEW)
        self.assertEqual(response.status_code, 200, response.content)
        self.user.refresh_from_db()
        self.assertFalse(self.user.check_password(self.OLD))
        self.assertTrue(self.user.check_password(self.NEW))
        self.assertEqual(self.client.get('/api/auth/session/').status_code, 200)
        fresh = APIClient()
        self.assertEqual(fresh.post('/api/auth/login/',
                                    {'email': 'changer@school.iq', 'password': self.NEW},
                                    format='json').status_code, 200)
        self.assertEqual(fresh.post('/api/auth/login/',
                                    {'email': 'changer@school.iq', 'password': self.OLD},
                                    format='json').status_code, 400)


class PasswordResetTests(TestCase):
    """استعادة كلمة المرور بالرابط الموقّع — لا كشف للبريد، والرمز يُستعمل مرة."""

    OLD = 'Str0ng-Pass-2026'
    NEW = 'R3set-Pass-2027'
    GENERIC = ('إن كان هذا البريد مسجلاً في النظام فقد أُرسل إليه رابط إعادة التعيين.')

    def setUp(self):
        from django.core.cache import cache

        cache.clear()
        self.client = APIClient()
        self.school = f.make_school()
        self.user = f.make_user(email='forgot@school.iq', school=self.school)

    def tearDown(self):
        from django.core.cache import cache

        cache.clear()

    def request_link(self, email='forgot@school.iq'):
        return self.client.post('/api/auth/forgot-password/', {'email': email}, format='json')

    def token_from_mail(self):
        from django.core.mail import outbox

        body = outbox[-1].body
        start = body.index('token=') + len('token=')
        return body[start:].split('\n')[0].strip()

    def reset(self, token, new_password=NEW):
        return self.client.post('/api/auth/reset-password/',
                                {'token': token, 'new_password': new_password}, format='json')

    def test_unknown_email_gets_same_reply_and_no_mail(self):
        from django.core import mail

        response = self.request_link('ghost@school.iq')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.data['detail'], self.GENERIC)
        self.assertEqual(len(mail.outbox), 0)

    def test_known_and_unknown_emails_are_indistinguishable(self):
        self.assertEqual(self.request_link('forgot@school.iq').data['detail'],
                         self.request_link('ghost@school.iq').data['detail'])

    def test_inactive_user_receives_no_link(self):
        from django.core import mail

        self.user.is_active = False
        self.user.save(update_fields=['is_active'])
        self.assertEqual(self.request_link().status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

    def test_link_is_mailed_to_the_account_only(self):
        from django.core import mail

        self.request_link()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['forgot@school.iq'])
        self.assertIn('reset-password.html?token=', mail.outbox[0].body)

    def test_reset_with_valid_token_changes_password_and_allows_login(self):
        self.request_link()
        response = self.reset(self.token_from_mail())
        self.assertEqual(response.status_code, 200, response.content)
        self.user.refresh_from_db()
        self.assertFalse(self.user.check_password(self.OLD))
        self.assertTrue(self.user.check_password(self.NEW))
        self.assertEqual(APIClient().post('/api/auth/login/',
                                          {'email': 'forgot@school.iq', 'password': self.NEW},
                                          format='json').status_code, 200)

    def test_token_cannot_be_reused_after_reset(self):
        self.request_link()
        token = self.token_from_mail()
        self.assertEqual(self.reset(token).status_code, 200)
        second = self.client.post('/api/auth/reset-password/',
                                  {'token': token, 'new_password': 'An0ther-Pass-2028'},
                                  format='json')
        self.assertEqual(second.status_code, 400, second.content)
        self.assertIn('token', second.data)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(self.NEW))

    def test_weak_new_password_is_rejected(self):
        self.request_link()
        response = self.reset(self.token_from_mail(), new_password='password123456')
        self.assertEqual(response.status_code, 400, response.content)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(self.OLD))

    def test_tampered_token_is_rejected(self):
        self.request_link()
        token = self.token_from_mail()
        forged = token[:-4] + ('abcd' if token[-4:] != 'abcd' else 'efgh')
        response = self.reset(forged)
        self.assertEqual(response.status_code, 400, response.content)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(self.OLD))

    def test_expired_token_is_rejected(self):
        from unittest import mock

        from schoolx.accounts import password_reset

        self.request_link()
        token = self.token_from_mail()
        with mock.patch.object(password_reset, 'MAX_AGE_SECONDS', -1):
            response = self.reset(token)
        self.assertEqual(response.status_code, 400, response.content)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(self.OLD))

    def test_forgot_endpoint_needs_csrf_like_login(self):
        """البوابة المجهولة لا تُفتح بدون رمز CSRF — POST بلا جلسة من صفحة أخرى مرفوض."""
        csrf_client = APIClient(enforce_csrf_checks=True)
        response = csrf_client.post('/api/auth/forgot-password/',
                                    {'email': 'forgot@school.iq'}, format='json')
        self.assertEqual(response.status_code, 403, response.content)
