"""اختبارات الطلاب والانتساب والعزل بين المدارس."""
from django.test import TestCase
from rest_framework.test import APIClient

from schoolx.academics.models import Enrollment
from schoolx.common import factories as f
from schoolx.students.models import Guardian, Student, StudentGuardian


class StudentApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.other = f.make_school(code='SECND', name='مدرسة ثانية')
        self.user = f.make_user(email='reg@school.iq', school=self.school)
        f.grant(self.user, self.school, 'sx_students.view', 'sx_students.manage',
                'academic.view', 'academic.manage')
        self.client.post('/api/auth/login/', {'email': 'reg@school.iq',
                                             'password': 'Str0ng-Pass-2026'}, format='json')
        self.year = f.make_year(self.school)
        self.classroom = f.make_class(self.school)

    def payload(self, **overrides):
        data = {'code': 'ST-2024-0847', 'full_name': 'زينب محمد رضا', 'gender': 'F',
                'birth_date': '2013-05-12', 'nationality': 'عراقي',
                'governorate': 'بغداد', 'primary_phone': '07815678901',
                'status': 'active'}
        data.update(overrides)
        return data

    def create(self, **overrides):
        return self.client.post('/api/students/', self.payload(**overrides), format='json')

    def test_create_persists_to_database(self):
        response = self.create()
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(Student.objects.filter(school=self.school).count(), 1)
        self.assertEqual(response.data['code'], 'ST-2024-0847')

    def test_rejects_duplicate_code_in_same_school(self):
        self.create()
        response = self.create()
        self.assertEqual(response.status_code, 400)
        self.assertIn('code', response.data)

    def test_allows_same_code_in_different_school(self):
        """الرمز فريد داخل المدرسة لا عالمياً — كل مدرسة ترقّم طلابها باستقلال."""
        self.create()
        other_user = f.make_user(email='reg2@school.iq', school=self.other)
        f.grant(other_user, self.other, 'sx_students.view', 'sx_students.manage')
        client = APIClient()
        client.post('/api/auth/login/', {'email': 'reg2@school.iq',
                                         'password': 'Str0ng-Pass-2026'}, format='json')
        response = client.post('/api/students/', self.payload(), format='json')
        self.assertEqual(response.status_code, 201, response.content)

    def test_rejects_invalid_iraqi_phone(self):
        response = self.create(primary_phone='07112345678')
        self.assertEqual(response.status_code, 400)
        self.assertIn('primary_phone', response.data)

    def test_rejects_future_birth_date(self):
        response = self.create(birth_date='2099-01-01')
        self.assertEqual(response.status_code, 400)

    def test_rejects_malformed_national_id(self):
        response = self.create(national_id='12345')
        self.assertEqual(response.status_code, 400)

    def test_list_is_limited_to_active_school(self):
        self.create()
        f.make_student(self.other, code='OTHER-1')
        response = self.client.get('/api/students/')
        self.assertEqual(response.data['count'], 1)
        codes = [row['code'] for row in response.data['results']]
        self.assertEqual(codes, ['ST-2024-0847'])

    def test_update_and_search(self):
        created = self.create().data
        response = self.client.patch(f"/api/students/{created['id']}/",
                                     {'full_name': 'زينب محمد علي'}, format='json')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(Student.objects.get(pk=created['id']).full_name, 'زينب محمد علي')
        found = self.client.get('/api/students/?search=علي').data
        self.assertEqual(found['count'], 1)

    def test_delete_archives_instead_of_removing(self):
        created = self.create().data
        self.assertEqual(self.client.delete(f"/api/students/{created['id']}/").status_code, 204)
        self.assertTrue(Student.objects.get(pk=created['id']).is_archived)
        self.assertEqual(self.client.get('/api/students/').data['count'], 0)
        self.assertEqual(self.client.get('/api/students/?archived=1').data['count'], 1)

    def test_filter_by_grade_and_class(self):
        created = self.create(current_class=self.classroom.pk, academic_year=self.year.pk).data
        self.assertEqual(Enrollment.objects.filter(student_id=created['id']).count(), 1)
        response = self.client.get(f"/api/students/?class={self.classroom.pk}")
        self.assertEqual(response.data['count'], 1)

    def test_cross_school_class_assignment_is_rejected(self):
        other_class = f.make_class(self.other, label='7-A')
        response = self.create(current_class=other_class.pk)
        self.assertEqual(response.status_code, 400, response.content)

    def test_payload_cannot_forge_school(self):
        """إرسال school في جسم الطلب لا ينقل السجل إلى مدرسة أخرى."""
        response = self.client.post('/api/students/',
                                    self.payload(school=self.other.pk), format='json')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(Student.objects.get(pk=response.data['id']).school_id, self.school.pk)


class GuardianApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.user = f.make_user(email='g@school.iq', school=self.school)
        f.grant(self.user, self.school, 'sx_students.view', 'sx_students.manage')
        self.client.post('/api/auth/login/', {'email': 'g@school.iq',
                                             'password': 'Str0ng-Pass-2026'}, format='json')

    def test_create_and_link_to_student(self):
        student = self.client.post('/api/students/', {
            'code': 'ST-1', 'full_name': 'علي حسين', 'gender': 'M',
            'birth_date': '2011-09-03', 'primary_phone': '07516789012'}, format='json').data
        guardian = self.client.post('/api/guardians/', {
            'full_name': 'حسين عبد كريم', 'relation': 'father',
            'phone': '07516789012'}, format='json')
        self.assertEqual(guardian.status_code, 201, guardian.content)
        link = self.client.post('/api/student-guardians/', {
            'student': student['id'], 'guardian': guardian.data['id'],
            'is_primary': True, 'pickup_allowed': True}, format='json')
        self.assertEqual(link.status_code, 201, link.content)
        self.assertEqual(Guardian.objects.filter(school=self.school).count(), 1)

    def test_duplicate_guardian_phone_rejected(self):
        self.client.post('/api/guardians/', {'full_name': 'أ', 'relation': 'father',
                                            'phone': '07701112223'}, format='json')
        response = self.client.post('/api/guardians/', {'full_name': 'ب', 'relation': 'father',
                                                       'phone': '07701112223'}, format='json')
        self.assertEqual(response.status_code, 400)


class EnrollmentApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.year = f.make_year(self.school)
        self.classroom = f.make_class(self.school)
        self.student = f.make_student(self.school)
        self.user = f.make_user(email='e@school.iq', school=self.school)
        f.grant(self.user, self.school, 'academic.view', 'academic.manage',
                'sx_students.view')
        self.client.post('/api/auth/login/', {'email': 'e@school.iq',
                                             'password': 'Str0ng-Pass-2026'}, format='json')

    def test_create_enrollment(self):
        response = self.client.post('/api/enrollments/', {
            'student': self.student.pk, 'school_class': self.classroom.pk,
            'academic_year': self.year.pk, 'enrolled_on': '2024-09-01',
            'status': 'active'}, format='json')
        self.assertEqual(response.status_code, 201, response.content)

    def test_duplicate_enrollment_for_same_year_rejected(self):
        data = {'student': self.student.pk, 'school_class': self.classroom.pk,
                'academic_year': self.year.pk, 'enrolled_on': '2024-09-01', 'status': 'active'}
        self.client.post('/api/enrollments/', data, format='json')
        response = self.client.post('/api/enrollments/', data, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Enrollment.objects.count(), 1)


class CrossTenantForeignKeyTests(TestCase):
    """منع حقن مفاتيح أجنبية من مدرسة أخرى — الثغرة الأخطر في نظام متعدد المدارس."""

    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.other = f.make_school(code='OTH', name='مدرسة أخرى')
        self.user = f.make_user(email='inject@school.iq', school=self.school)
        f.grant(self.user, self.school, 'sx_students.view', 'sx_students.manage',
                'academic.view', 'academic.manage')
        self.client.post('/api/auth/login/', {'email': 'inject@school.iq',
                                             'password': 'Str0ng-Pass-2026'}, format='json')
        self.foreign_year = f.make_year(self.other, code='YR-OTH')
        self.foreign_class = f.make_class(self.other)
        self.foreign_stage = f.make_stage(self.other, name='مرحلة أجنبية')
        self.foreign_student = f.make_student(self.other, code='S-OTH')

    def payload(self, **overrides):
        data = {'code': 'ST-INJ', 'full_name': 'طالب حقن', 'gender': 'M',
                'birth_date': '2013-01-01'}
        data.update(overrides)
        return data

    def test_rejects_foreign_current_class(self):
        response = self.client.post('/api/students/',
                                    self.payload(current_class=self.foreign_class.pk),
                                    format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('current_class', response.data)

    def test_rejects_foreign_academic_year(self):
        response = self.client.post('/api/students/',
                                    self.payload(academic_year=self.foreign_year.pk),
                                    format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('academic_year', response.data)

    def test_rejects_foreign_stage(self):
        response = self.client.post('/api/students/', self.payload(stage=self.foreign_stage.pk),
                                    format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('stage', response.data)

    def test_rejects_foreign_student_in_enrollment(self):
        response = self.client.post('/api/enrollments/', {
            'student': self.foreign_student.pk,
            'school_class': f.make_class(self.school).pk,
            'academic_year': f.make_year(self.school).pk,
            'enrolled_on': '2024-09-01', 'status': 'active'}, format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('student', response.data)

    def test_same_school_references_are_accepted(self):
        year = f.make_year(self.school, code='YR-OWN')
        classroom = f.make_class(self.school)
        response = self.client.post('/api/students/',
                                    self.payload(academic_year=year.pk,
                                                 current_class=classroom.pk),
                                    format='json')
        self.assertEqual(response.status_code, 201, response.content)


class StudentListQueryScalingTests(TestCase):
    """قائمة الطلاب يجب أن تُقرأ بعدد استعلامات ثابت مهما بلغ عددهم."""

    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.year = f.make_year(self.school)
        self.classroom = f.make_class(self.school)
        self.user = f.make_user(email='bulk@school.iq', school=self.school)
        f.grant(self.user, self.school, 'sx_students.view', 'sx_students.manage',
                'academic.view', 'academic.manage')
        self.client.post('/api/auth/login/', {'email': 'bulk@school.iq',
                                             'password': 'Str0ng-Pass-2026'}, format='json')

    def seed(self, start, count):
        for i in range(start, start + count):
            student = f.make_student(self.school, code=f'B{i}', full_name=f'طالب {i}')
            Enrollment.objects.create(school=self.school, student=student,
                                      school_class=self.classroom, academic_year=self.year,
                                      enrolled_on='2024-09-01', status='active')
            guardian = Guardian.objects.create(school=self.school, full_name=f'ولي {i}',
                                              relation='father', phone=f'07701{i:06d}')
            StudentGuardian.objects.create(school=self.school, student=student,
                                           guardian=guardian, is_primary=True)

    def measure(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        with CaptureQueriesContext(connection) as captured:
            response = self.client.get('/api/students/')
        self.assertEqual(response.status_code, 200, response.content)
        return len(captured), response.data['results']

    def test_doubling_students_does_not_double_queries(self):
        self.seed(1, 10)
        small, rows_small = self.measure()
        self.seed(11, 10)
        large, rows_large = self.measure()
        self.assertEqual(len(rows_small), 10)
        self.assertEqual(len(rows_large), 20)
        self.assertEqual(large, small, f'{small} استعلاماً لعشرة، {large} لعشرين')

    def test_list_carries_class_and_guardian_data(self):
        self.seed(1, 3)
        _, rows = self.measure()
        self.assertEqual(rows[0]['class_info']['label'], self.classroom.label)
        self.assertEqual(len(rows[0]['guardian_phones']), 1)


class StudentUiEndpointTests(TestCase):
    """ما تحتاجه صفحة الطلاب الحقيقية: رمز تلقائي، فلترة بالشعبة، وأسماء الأولياء."""

    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.year = f.make_year(self.school)
        self.user = f.make_user(email='ui@school.iq', school=self.school)
        f.grant(self.user, self.school, 'sx_students.view', 'sx_students.manage',
                'academic.view', 'academic.manage')
        self.client.post('/api/auth/login/', {'email': 'ui@school.iq',
                                             'password': 'Str0ng-Pass-2026'}, format='json')
        self.class_a = f.make_class(self.school, grade=7, section_name='أ')
        self.class_b = f.make_class(self.school, grade=7, section_name='ب')

    def enroll(self, code, classroom, name='طالب'):
        student = f.make_student(self.school, code=code, full_name=name)
        Enrollment.objects.create(school=self.school, student=student, school_class=classroom,
                                  academic_year=self.year, enrolled_on='2024-09-01',
                                  status='active')
        guardian = Guardian.objects.create(school=self.school, full_name=f'ولي {code}',
                                           phone='07701' + '0' * 6)
        StudentGuardian.objects.create(school=self.school, student=student, guardian=guardian,
                                       is_primary=True)
        return student

    def test_code_is_generated_when_omitted(self):
        from django.utils import timezone

        first = self.client.post('/api/students/',
                                 {'full_name': 'بلا رمز', 'gender': 'M',
                                  'birth_date': '2012-01-01'}, format='json')
        self.assertEqual(first.status_code, 201, first.content)
        self.assertEqual(first.data['code'], f'ST-{timezone.localdate().year}-0001')
        second = self.client.post('/api/students/',
                                  {'full_name': 'بلا رمز ثانٍ', 'gender': 'F',
                                   'birth_date': '2012-01-02'}, format='json')
        self.assertEqual(second.status_code, 201, second.content)
        self.assertEqual(second.data['code'], f'ST-{timezone.localdate().year}-0002')

    def test_explicit_code_still_wins(self):
        response = self.client.post('/api/students/',
                                    {'code': 'VIP-1', 'full_name': 'برمز', 'gender': 'M',
                                     'birth_date': '2012-01-01'}, format='json')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.data['code'], 'VIP-1')

    def test_section_and_page_size_filters(self):
        self.enroll('S-A1', self.class_a, 'في أ')
        self.enroll('S-B1', self.class_b, 'في ب')
        response = self.client.get('/api/students/?section=ب&page_size=1')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['full_name'], 'في ب')

    def test_list_exposes_guardian_name_and_enrolled_on(self):
        self.enroll('S-G1', self.class_a, 'طالب قائمة')
        rows = self.client.get('/api/students/').data['results']
        self.assertEqual(rows[0]['guardian_name'], 'ولي S-G1')
        self.assertEqual(str(rows[0]['enrolled_on']), '2024-09-01')

    def test_joined_after_filters_by_enrollment_date(self):
        self.enroll('S-J1', self.class_a, 'قديم')
        recent = self.client.get('/api/students/?joined_after=2020-01-01').data['count']
        future = self.client.get('/api/students/?joined_after=2030-01-01').data['count']
        self.assertEqual((recent, future), (1, 0))

    def test_guardian_phone_lookup_reuses_existing_record(self):
        created = self.client.post('/api/guardians/',
                                   {'full_name': 'حسن علي', 'relation': 'father',
                                    'phone': '07701112233'}, format='json')
        self.assertEqual(created.status_code, 201, created.content)
        found = self.client.get('/api/guardians/?phone=07701112233')
        self.assertEqual(found.data['count'], 1)
        self.assertEqual(self.client.get('/api/guardians/?phone=07709999999').data['count'], 0)

    def test_primary_guardian_is_the_one_listed(self):
        student = self.enroll('S-P1', self.class_a, 'مرتبط')
        second = Guardian.objects.create(school=self.school, full_name='الأم سارة',
                                         phone='07702223344')
        StudentGuardian.objects.create(school=self.school, student=student, guardian=second,
                                       is_primary=False)
        row = self.client.get('/api/students/?search=S-P1').data['results'][0]
        self.assertEqual(row['guardian_name'], 'ولي S-P1')
