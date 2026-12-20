"""اختبارات الموارد البشرية والرواتب: العزل بين المدارس، بوابة الصلاحية، سلامة الأرقام."""
from datetime import date
from decimal import Decimal
from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from schoolx.academics.models import Subject
from schoolx.common import factories as f
from schoolx.hr.models import AttendanceLog, LeaveRequest, PayrollEntry, PayrollRun, StaffProfile
from schoolx.hr.serializers import StaffProfileSerializer

PASSWORD = 'Str0ng-Pass-2026'


class HrClientMixin:
    def login(self, email, *codes):
        self.client = APIClient()
        self.user = f.make_user(email=email, school=self.school)
        f.grant(self.user, self.school, *codes)
        response = self.client.post('/api/auth/login/',
                                   {'email': email, 'password': PASSWORD}, format='json')
        self.assertEqual(response.status_code, 200, response.content)


class StaffProfileTests(HrClientMixin, TestCase):
    def setUp(self):
        self.school = f.make_school()
        self.other = f.make_school(code='HROTH', name='مدرسة أخرى')
        self.login('hr@school.iq', 'sx_hr.view', 'sx_hr.manage')

    def test_list_is_limited_to_active_school(self):
        f.make_staff(self.school, code='T-1')
        f.make_staff(self.other, code='T-9', email='other@school.iq')
        response = self.client.get('/api/staff/')
        codes = [s['code'] for s in response.data['results']]
        self.assertEqual(codes, ['T-1'])

    def test_foreign_staff_detail_is_hidden(self):
        foreign = f.make_staff(self.other, code='T-9', email='other@school.iq')
        self.assertEqual(self.client.get(f'/api/staff/{foreign.pk}/').status_code, 404)

    def test_duplicate_code_within_school_rejected(self):
        f.make_staff(self.school, code='T-1')
        response = self.client.post('/api/staff/',
                                    {'code': 'T-1', 'full_name': 'معلم آخر',
                                     'kind': 'teacher', 'hired_on': '2020-09-01'}, format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('code', response.data)

    def test_same_code_in_another_school_is_allowed(self):
        """الرمز فريد داخل المدرسة لا على مستوى المنصة — الصناعة المتكررة خطأ مقصود."""
        f.make_staff(self.other, code='T-1', email='other@school.iq')
        response = self.client.post('/api/staff/',
                                    {'code': 'T-1', 'full_name': 'معلم من مدرستي',
                                     'kind': 'teacher', 'hired_on': '2020-09-01',
                                     'phone': '07701999888'}, format='json')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(StaffProfile.objects.filter(code='T-1').count(), 2)

    def test_subject_from_another_school_is_rejected(self):
        foreign_subject = Subject.objects.create(school=self.other, code='PHY', name='الفيزياء')
        response = self.client.post('/api/staff/',
                                    {'code': 'T-2', 'full_name': 'معلم فيزياء',
                                     'kind': 'teacher', 'hired_on': '2020-09-01',
                                     'subject': foreign_subject.pk}, format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertFalse(StaffProfile.objects.filter(code='T-2').exists())

    def test_delete_archives_instead_of_erasing(self):
        staff = f.make_staff(self.school, code='T-1')
        self.assertEqual(self.client.delete(f'/api/staff/{staff.pk}/').status_code, 204)
        staff.refresh_from_db()
        self.assertTrue(staff.is_archived)
        self.assertEqual(self.client.get('/api/staff/').data['results'], [])

    def test_read_without_hr_view_is_forbidden(self):
        outsider = APIClient()
        user = f.make_user(email='outsider@school.iq', school=self.school)
        f.grant(user, self.school, 'sx_students.view')
        outsider.post('/api/auth/login/', {'email': 'outsider@school.iq',
                                           'password': PASSWORD}, format='json')
        self.assertEqual(outsider.get('/api/staff/').status_code, 403)


class LeaveRequestTests(HrClientMixin, TestCase):
    def setUp(self):
        self.school = f.make_school()
        self.other = f.make_school(code='LVOTH', name='مدرسة الإجازات')
        self.login('leave@school.iq', 'sx_hr.view', 'sx_hr.manage')
        self.staff = f.make_staff(self.school, code='T-1')

    def payload(self, **kwargs):
        data = {'staff': self.staff.pk, 'kind': 'اعتيادية', 'start_date': '2025-03-01',
                'end_date': '2025-03-05', 'days': 5, 'reason': 'ظرف عائلي'}
        data.update(kwargs)
        return data

    def test_end_before_start_rejected(self):
        response = self.client.post('/api/leaves/', self.payload(end_date='2025-02-01', days=1),
                                    format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('end_date', response.data)

    def test_wrong_day_count_rejected(self):
        response = self.client.post('/api/leaves/', self.payload(days=9), format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('days', response.data)

    def test_staff_of_another_school_rejected(self):
        foreign = f.make_staff(self.other, code='T-7', email='foreign@school.iq')
        response = self.client.post('/api/leaves/', self.payload(staff=foreign.pk), format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('staff', response.data)

    def test_decided_by_comes_from_the_session_not_the_payload(self):
        """من يعتمد القرار يُنسَب من الجلسة — جسم الطلب لا يحدد هوية المقرِّر."""
        leave = LeaveRequest.objects.create(school=self.school, staff=self.staff,
                                            kind='اعتيادية', start_date=date(2025, 3, 1),
                                            end_date=date(2025, 3, 2), days=2)
        impostor = f.make_user(email='impostor@school.iq', school=self.school)
        response = self.client.patch(f'/api/leaves/{leave.pk}/',
                                     {'decision': LeaveRequest.Decision.APPROVED,
                                      'decided_by': impostor.pk}, format='json')
        self.assertEqual(response.status_code, 200, response.content)
        leave.refresh_from_db()
        self.assertEqual(leave.decided_by_id, self.user.pk)
        self.assertEqual(leave.decision, LeaveRequest.Decision.APPROVED)


class PayrollTests(HrClientMixin, TestCase):
    def setUp(self):
        self.school = f.make_school()
        self.other = f.make_school(code='PYOTH', name='مدرسة الرواتب')
        self.login('payroll@school.iq', 'sx_finance.view', 'sx_finance.manage')
        self.staff = f.make_staff(self.school, code='T-1', base_salary=750000)
        self.run = PayrollRun.objects.create(school=self.school, period=date(2025, 3, 1))

    def test_one_run_per_period_per_school(self):
        response = self.client.post('/api/payroll-runs/',
                                    {'period': '2025-03-01', 'status': 'pending'}, format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('period', response.data)

    def test_same_period_in_another_school_is_allowed(self):
        response = self.client.post('/api/payroll-runs/',
                                    {'period': '2025-03-01', 'status': 'pending'}, format='json')
        self.assertEqual(response.status_code, 400)  # مدرستي مشغولة
        other_client = APIClient()
        manager = f.make_user(email='boss2@school.iq', school=self.other)
        f.grant(manager, self.other, 'sx_finance.view', 'sx_finance.manage')
        other_client.post('/api/auth/login/', {'email': 'boss2@school.iq',
                                               'password': PASSWORD}, format='json')
        self.assertEqual(other_client.post('/api/payroll-runs/',
                                           {'period': '2025-03-01', 'status': 'pending'},
                                           format='json').status_code, 201)

    def test_total_net_excludes_archived_entries(self):
        """السطر المؤرشف (الحذف soft) لا يبقى داخل إجمالي المسير المدفوع."""
        PayrollEntry.objects.create(school=self.school, payroll=self.run, staff=self.staff,
                                    basic_salary=100000, net_salary=100000)
        second = f.make_staff(self.school, code='T-2', email='t2@school.iq',
                              base_salary=200000)
        dead = PayrollEntry.objects.create(school=self.school, payroll=self.run, staff=second,
                                           basic_salary=200000, net_salary=200000)
        dead.is_archived = True
        dead.save(update_fields=['is_archived'])
        response = self.client.get(f'/api/payroll-runs/{self.run.pk}/')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(float(response.data['total_net']), 100000.0)

    def test_net_salary_is_computed_on_the_server(self):
        response = self.client.post('/api/payroll-entries/',
                                    {'payroll': self.run.pk, 'staff': self.staff.pk,
                                     'basic_salary': '750000.00', 'allowances': '100000.00',
                                     'deductions': '25000.00'}, format='json')
        self.assertEqual(response.status_code, 201, response.content)
        entry = PayrollEntry.objects.get(pk=response.data['id'])
        self.assertEqual(entry.net_salary, Decimal('825000.00'))

    def test_client_supplied_net_salary_is_recomputed(self):
        """لا يثق الخادم بالصافي المُرسل — يُعاد حسابه من الأساسي والبدلات والخصومات."""
        response = self.client.post('/api/payroll-entries/',
                                    {'payroll': self.run.pk, 'staff': self.staff.pk,
                                     'basic_salary': '100000.00', 'allowances': '0.00',
                                     'deductions': '0.00', 'net_salary': '9999999.00'},
                                    format='json')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(PayrollEntry.objects.get(pk=response.data['id']).net_salary,
                         Decimal('100000.00'))

    def test_negative_net_rejected(self):
        response = self.client.post('/api/payroll-entries/',
                                    {'payroll': self.run.pk, 'staff': self.staff.pk,
                                     'basic_salary': '100000.00', 'allowances': '0.00',
                                     'deductions': '500000.00'}, format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('net_salary', response.data)

    def test_duplicate_staff_in_one_run_rejected(self):
        PayrollEntry.objects.create(school=self.school, payroll=self.run, staff=self.staff,
                                    basic_salary=750000, net_salary=750000)
        response = self.client.post('/api/payroll-entries/',
                                    {'payroll': self.run.pk, 'staff': self.staff.pk,
                                     'basic_salary': '750000.00'}, format='json')
        self.assertEqual(response.status_code, 400, response.content)

    def test_foreign_payroll_run_is_not_reachable(self):
        foreign_staff = f.make_staff(self.other, code='T-8', email='t8@school.iq')
        foreign_run = PayrollRun.objects.create(school=self.other, period=date(2025, 3, 1))
        self.assertEqual(self.client.get(f'/api/payroll-runs/{foreign_run.pk}/').status_code, 404)
        response = self.client.post('/api/payroll-entries/',
                                    {'payroll': foreign_run.pk, 'staff': foreign_staff.pk,
                                     'basic_salary': '100.00'}, format='json')
        self.assertEqual(response.status_code, 400, response.content)

    def test_payroll_needs_finance_not_hr(self):
        """الرواتب مالية: صلاحية hr.view لا تكفي لقراءتها."""
        hr_only = APIClient()
        clerk = f.make_user(email='hrely@school.iq', school=self.school)
        f.grant(clerk, self.school, 'sx_hr.view')
        hr_only.post('/api/auth/login/', {'email': 'hrely@school.iq',
                                          'password': PASSWORD}, format='json')
        self.assertEqual(hr_only.get('/api/payroll-runs/').status_code, 403)
        self.assertEqual(hr_only.get('/api/staff/').status_code, 200)


class StaffAttendanceTests(HrClientMixin, TestCase):
    def setUp(self):
        self.school = f.make_school()
        self.other = f.make_school(code='ATOTH', name='مدرسة الحضور')
        self.login('att@school.iq', 'sx_hr.view', 'sx_hr.manage')
        self.staff = f.make_staff(self.school, code='T-1')

    def test_one_log_per_staff_per_day(self):
        AttendanceLog.objects.create(school=self.school, staff=self.staff,
                                     date=date(2025, 3, 2), status=AttendanceLog.Status.PRESENT)
        response = self.client.post('/api/staff-attendance/',
                                    {'staff': self.staff.pk, 'date': '2025-03-02',
                                     'status': 'present'}, format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('date', response.data)

    def test_updating_a_log_does_not_collide_with_itself(self):
        log = AttendanceLog.objects.create(school=self.school, staff=self.staff,
                                          date=date(2025, 3, 2),
                                          status=AttendanceLog.Status.PRESENT)
        response = self.client.patch(f'/api/staff-attendance/{log.pk}/',
                                     {'status': AttendanceLog.Status.LATE}, format='json')
        self.assertEqual(response.status_code, 200, response.content)
        log.refresh_from_db()
        self.assertEqual(log.status, AttendanceLog.Status.LATE)

    def test_foreign_staff_log_rejected(self):
        foreign = f.make_staff(self.other, code='T-3', email='t3@school.iq')
        response = self.client.post('/api/staff-attendance/',
                                    {'staff': foreign.pk, 'date': '2025-03-03',
                                     'status': 'present'}, format='json')
        self.assertEqual(response.status_code, 400, response.content)

    def test_date_range_filter(self):
        AttendanceLog.objects.create(school=self.school, staff=self.staff, date=date(2025, 3, 2),
                                     status=AttendanceLog.Status.PRESENT)
        AttendanceLog.objects.create(school=self.school, staff=self.staff, date=date(2025, 4, 2),
                                     status=AttendanceLog.Status.ABSENT)
        response = self.client.get('/api/staff-attendance/', {'from': '2025-03-01',
                                                             'to': '2025-03-31'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['results']), 1)


class ConstraintRaceTests(HrClientMixin, TestCase):
    """سباق الكتابة: من يقرأ ثم يكتب قد يمرّ بفحص المسلسل ويصطدم بقيد القاعدة.

    الفحص هنا يحاكي ذلك بتعطيل فحص الوجود في validate_code — المتبقّي هو قيد
    uniq_staff_code_per_school، ويجب أن يردّ 409 لا 500 وأن تبقى القاعدة سليمة.
    """

    def setUp(self):
        self.school = f.make_school()
        self.login('race@school.iq', 'sx_hr.view', 'sx_hr.manage')
        f.make_staff(self.school, code='T-1')

    def test_integrity_error_becomes_409_not_500(self):
        payload = {'code': 'T-1', 'full_name': 'مكرر عن طريق السباق',
                   'kind': 'teacher', 'hired_on': '2021-09-01', 'phone': '07701222333'}
        with mock.patch.object(StaffProfileSerializer, 'validate_code',
                               lambda self, value: value):
            response = self.client.post('/api/staff/', payload, format='json')
        self.assertEqual(response.status_code, 409, response.content)
        self.assertEqual(StaffProfile.objects.filter(code='T-1').count(), 1)

    def test_failed_race_does_not_commit_partial_row(self):
        with mock.patch.object(StaffProfileSerializer, 'validate_code',
                               lambda self, value: value):
            self.client.post('/api/staff/', {'code': 'T-1', 'full_name': 'مرحلة أولى',
                                            'kind': 'teacher', 'hired_on': '2021-09-01',
                                            'phone': '07701444555'}, format='json')
        self.assertFalse(StaffProfile.objects.filter(full_name='مرحلة أولى').exists())

    def test_guard_does_not_swallow_unrelated_errors(self):
        """الحارس يستثني IntegrityError وحدها: خطأ برمجي آخر يجب أن يبقى ظاهراً لا 409."""
        with mock.patch('schoolx.hr.serializers.StaffProfileSerializer.create',
                        side_effect=ValueError('خطأ برمجي غير متوقع')):
            with self.assertRaises(ValueError):
                self.client.post('/api/staff/',
                                 {'code': 'T-5', 'full_name': 'لن يُحفظ',
                                  'kind': 'teacher', 'hired_on': '2021-09-01',
                                  'phone': '07701666777'}, format='json')
