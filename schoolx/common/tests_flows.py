"""اختبار تدفّق كامل من تسجيل الدخول إلى الراتب: يمرّ عبر HTTP API فقط ببيانات تركيبية.

الهدف هو السلوك من طرف إلى طرف كما تفعله الواجهة — لا اختبار دالة معزولة. كل
الكائنات تُنشأ عبر نقاط النهاية، وتُقرأ من نقطة نهاية أخرى، ولا تُمسّ قاعدة بيانات
الإنتاج إطلاقاً (تُبنى قاعدة اختبار من الصفر).
"""
from django.test import TestCase
from rest_framework.test import APIClient

from schoolx.common import factories as f

PASSWORD = 'Str0ng-Pass-2026'
TODAYISH = '2026-10-05'


class FullSchoolYearFlowTests(TestCase):
    """مدير مدرسة يبني سنة كاملة: سنة → بنية → طالب → حضور → راتب."""

    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.root = f.make_user(email='principal@school.iq', school=self.school,
                                full_name='مدير المدرسة')
        f.grant(self.root, self.school, *f.ALL_CODES)
        self.login('principal@school.iq')

    def login(self, email, password=PASSWORD):
        response = self.client.post('/api/auth/login/', {'email': email, 'password': password},
                                    format='json')
        self.assertEqual(response.status_code, 200, response.content)
        return response.data

    def post(self, url, payload, expected=201):
        response = self.client.post(url, payload, format='json')
        self.assertEqual(response.status_code, expected, f'{url}: {response.content}')
        return response.data

    def test_end_to_end_lifecycle(self):
        # ١) الجلسة بعد تسجيل الدخول تأتي من الخادم وتذكر المدرسة النشطة
        session = self.client.get('/api/auth/session/').data
        self.assertEqual(session['activeSchool']['code'], self.school.code)
        self.assertIn('sx_students.manage', session['permissions'])

        # ٢) السنة الدراسية
        year = self.post('/api/academic-years/',
                         {'school': self.school.pk, 'code': 'AY-2627', 'name': '2026 / 2027',
                          'start_date': '2026-09-01', 'end_date': '2027-06-30',
                          'status': 'active'})

        # ٣) البنية الأكاديمية: مرحلة ← شعبة ← صف، ومادة
        stage = self.post('/api/stages/', {'name': 'المتوسطة', 'grade_from': 7, 'grade_to': 9})
        section = self.post('/api/sections/', {'name': 'أ', 'capacity': 30})
        classroom = self.post('/api/classes/',
                              {'label': '7أ', 'grade_number': 7, 'stage': stage['id'],
                               'section': section['id'], 'room': 'قاعة ٣', 'capacity': 30})
        subject = self.post('/api/subjects/', {'code': 'MATH', 'name': 'الرياضيات',
                                               'weekly_hours': 5})

        # ٤) طالب يُسجَّل في الصف نفسه عبر الحقول Write-only
        student = self.post('/api/students/',
                            {'code': 'S-1001', 'full_name': 'علي حسين محمد', 'gender': 'M',
                             'birth_date': '2013-04-01', 'nationality': 'عراقي',
                             'governorate': 'بغداد', 'primary_phone': '07701234567',
                             'status': 'active', 'stage': stage['id'],
                             'current_class': classroom['id'], 'academic_year': year['id']})
        second = self.post('/api/students/',
                           {'code': 'S-1002', 'full_name': 'حسن علي كاظم', 'gender': 'M',
                            'birth_date': '2013-05-02', 'status': 'active',
                            'current_class': classroom['id'], 'academic_year': year['id']})

        # ٥) قائمة الطلاب تُظهر الصفّ والانتساب — أي أن الكتابة خُزِّنت فعلاً
        listed = self.client.get(f'/api/students/?search={student["code"]}').data
        self.assertEqual(listed['results'][0]['class_info']['label'], '7أ')
        guardian = self.post('/api/guardians/', {'full_name': 'حسين محمد علي',
                                                 'relation': 'father',
                                                 'phone': '07709998877'})
        self.post('/api/student-guardians/', {'student': student['id'],
                                             'guardian': guardian['id'],
                                             'is_primary': True})
        with_phones = self.client.get(f'/api/students/{student["id"]}/').data
        self.assertEqual(with_phones['guardian_phones'], ['07709998877'])

        # ٦) الانتساب ظهر تلقائياً من إنشاء الطالب
        enrollments = self.client.get(f'/api/enrollments/?student={student["id"]}').data
        self.assertEqual(len(enrollments['results']), 1)
        enrollment_ids = [e['id'] for e in
                          self.client.get('/api/enrollments/').data['results']]
        self.assertEqual(len(enrollment_ids), 2)
        first_enrollment, second_enrollment = enrollment_ids

        # ٧) المعلم وتكليفه بالمادة والصف
        teacher = self.post('/api/staff/', {'code': 'T-500', 'full_name': 'سارة محمد علي',
                                            'kind': 'teacher', 'hired_on': '2018-09-01',
                                            'base_salary': '750000.00',
                                            'subject': subject['id']})
        self.post('/api/teaching-assignments/',
                  {'teacher': teacher['id'], 'subject': subject['id'],
                   'school_class': classroom['id'], 'academic_year': year['id']})

        # ٨) الحضور: حصة يومية ثم دفعة كاملة، والتكرار ممنوع
        period = self.post('/api/attendance-periods/',
                           {'number': 1, 'label': 'الحصة الأولى', 'start_time': '08:00',
                            'end_time': '08:45'})
        self.post('/api/attendance-entries/',
                  {'academic_year': year['id'], 'enrollment': first_enrollment,
                   'date': TODAYISH, 'period': period['id'], 'status': 'present'})
        bulk_payload = {'academic_year': year['id'], 'date': TODAYISH,
                        'period': period['id'],
                        'entries': [{'enrollment': first_enrollment, 'status': 'absent'},
                                    {'enrollment': second_enrollment, 'status': 'present'}]}
        bulk = self.client.post('/api/attendance-entries/bulk/', bulk_payload, format='json')
        # السجل الأول كان موجوداً فتحدّث، والثاني جديد فَيُنشأ — الرد 201 وجود مُنشأ واحد
        self.assertEqual(bulk.status_code, 201, bulk.content)
        self.assertEqual(bulk.data['created'], 1)
        self.assertEqual(bulk.data['updated'], 1)

        again = self.client.post('/api/attendance-entries/bulk/', bulk_payload, format='json')
        self.assertEqual(again.status_code, 200, again.content)
        self.assertEqual((again.data['created'], again.data['updated']), (0, 2))
        self.assertEqual(self.client.get('/api/attendance-entries/').data['count'], 2)

        summary = self.client.get(f'/api/attendance-entries/summary/?date={TODAYISH}').data
        self.assertEqual(summary['total'], 2)
        self.assertEqual(summary['byStatus']['absent'], 1)
        self.assertEqual(summary['rate'], 50.0)

        # ٩) الراتب: مسير الشهر ثم سطر الموظف — الصافي يُحسب على الخادم
        payroll = self.post('/api/payroll-runs/', {'period': '2026-10-01',
                                                   'status': 'pending'})
        entry = self.post('/api/payroll-entries/',
                          {'payroll': payroll['id'], 'staff': teacher['id'],
                           'basic_salary': '750000.00', 'allowances': '50000.00',
                           'deductions': '25000.00'})
        self.assertEqual(entry['net_salary'], '775000.00')
        runs = self.client.get('/api/payroll-runs/').data['results']
        self.assertEqual(runs[0]['total_net'], 775000.0)

        # ١٠) الخروج ثم الدخول من جديد: البيانات باقية كما كُتبت
        self.assertEqual(self.client.post('/api/auth/logout/', {}, format='json').status_code,
                         200)
        self.assertEqual(self.client.get('/api/students/').status_code, 403)
        self.login('principal@school.iq')
        after = self.client.get('/api/students/').data
        self.assertEqual(after['count'], 2)
        self.assertEqual(self.client.get('/api/attendance-entries/').data['count'], 2)
        self.assertEqual(self.client.get('/api/payroll-entries/').data['results'][0]
                         ['net_salary'], '775000.00')
        self.assertEqual(second['code'], 'S-1002')

    def test_unauthorized_users_are_blocked_at_the_server(self):
        """صلاحية القراءة وحدها لا تكتب، والمدرسة الأخرى لا ترى شيئاً."""
        year = self.post('/api/academic-years/',
                         {'school': self.school.pk, 'code': 'AY-B', 'name': 'سنة ب',
                          'start_date': '2026-09-01', 'end_date': '2027-06-30',
                          'status': 'active'})
        classroom = self.post('/api/classes/', {'label': '8أ', 'grade_number': 8,
                                                'stage': self.post(
                                                    '/api/stages/',
                                                    {'name': 'مرحلة ب', 'grade_from': 8,
                                                     'grade_to': 9})['id'],
                                                'section': self.post(
                                                    '/api/sections/',
                                                    {'name': 'ب', 'capacity': 20})['id'],
                                                'academic_year': year['id']})
        student = self.post('/api/students/',
                            {'code': 'S-2001', 'full_name': 'زينب هاشم', 'gender': 'F',
                             'birth_date': '2012-01-01', 'status': 'active',
                             'current_class': classroom['id'], 'academic_year': year['id']})

        reader = f.make_user(email='reader2@school.iq', school=self.school)
        f.grant(reader, self.school, 'sx_students.view')
        reader_client = APIClient()
        reader_client.post('/api/auth/login/', {'email': 'reader2@school.iq',
                                               'password': PASSWORD}, format='json')
        self.assertEqual(reader_client.get('/api/students/').status_code, 200)
        self.assertEqual(reader_client.post('/api/students/',
                                            {'code': 'S-9999', 'full_name': 'محاولة',
                                             'gender': 'M', 'birth_date': '2013-01-01'},
                                            format='json').status_code, 403)

        other_school = f.make_school(code='OTHER2', name='مدرسة ثانية')
        outsider = f.make_user(email='out@school.iq', school=other_school)
        f.grant(outsider, other_school, *f.ALL_CODES)
        out_client = APIClient()
        out_client.post('/api/auth/login/', {'email': 'out@school.iq',
                                            'password': PASSWORD}, format='json')
        self.assertEqual(out_client.get(f'/api/students/{student["id"]}/').status_code, 404)
        self.assertEqual(out_client.get('/api/students/').data['count'], 0)

    def test_school_switch_changes_the_visible_data(self):
        """مدير في مدرستين يرى بيانات مدرسته النشطة فقط عند التبديل."""
        second_school = f.make_school(code='SWAP', name='مدرسة التبديل')
        f.make_membership(self.root, second_school)
        year = self.post('/api/academic-years/',
                         {'school': self.school.pk, 'code': 'AY-SW', 'name': 'سنة التبديل',
                          'start_date': '2026-09-01', 'end_date': '2027-06-30',
                          'status': 'active'})
        stage = self.post('/api/stages/', {'name': 'الابتدائية تبديل', 'grade_from': 1,
                                          'grade_to': 6})
        section = self.post('/api/sections/', {'name': 'ص', 'capacity': 20})
        classroom = self.post('/api/classes/', {'label': '1ص', 'grade_number': 1,
                                                'stage': stage['id'],
                                                'section': section['id'],
                                                'academic_year': year['id']})
        self.post('/api/students/', {'code': 'S-SW', 'full_name': 'طالب المدرسة الأولى',
                                     'gender': 'M', 'birth_date': '2015-01-01',
                                     'status': 'active', 'current_class': classroom['id'],
                                     'academic_year': year['id']})

        self.assertEqual(self.client.get('/api/students/').data['count'], 1)
        switched = self.post('/api/auth/school/', {'school_id': second_school.pk},
                             expected=200)
        self.assertEqual(switched['activeSchool']['code'], 'SWAP')
        self.assertEqual(self.client.get('/api/students/').data['count'], 0)
