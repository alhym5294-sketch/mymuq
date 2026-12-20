"""اختبارات البنية الأكاديمية: المواد والشعب والصفوف والتكليفات."""
from django.test import TestCase
from rest_framework.test import APIClient

from schoolx.academics.models import Enrollment, Subject, TeachingAssignment
from schoolx.common import factories as f
from schoolx.schools.models import AcademicYear


class AcademicApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.other = f.make_school(code='SECND')
        self.stage = f.make_stage(self.school)
        self.user = f.make_user(email='aca@school.iq', school=self.school)
        f.grant(self.user, self.school, 'academic.view', 'academic.manage',
                'sx_hr.view', 'sx_hr.manage')
        self.client.post('/api/auth/login/', {'email': 'aca@school.iq',
                                             'password': 'Str0ng-Pass-2026'}, format='json')

    def test_subject_code_unique_per_school(self):
        first = self.client.post('/api/subjects/', {'code': 'MATH', 'name': 'الرياضيات',
                                                   'weekly_hours': 5}, format='json')
        self.assertEqual(first.status_code, 201, first.content)
        again = self.client.post('/api/subjects/', {'code': 'MATH', 'name': 'الرياضيات ب'},
                                format='json')
        self.assertEqual(again.status_code, 400)

    def test_subject_code_is_translated_not_rejected(self):
        """الرمز يبقى لاتينياً في القاعدة — الترجمة مسؤولية الواجهة عبر subjects.*."""
        created = self.client.post('/api/subjects/', {'code': 'CHEM', 'name': 'الكيمياء',
                                                     'weekly_hours': 3}, format='json').data
        self.assertEqual(created['code'], 'CHEM')
        self.assertEqual(created['name'], 'الكيمياء')

    def test_section_name_unique_per_school(self):
        self.client.post('/api/sections/', {'name': 'A', 'capacity': 35}, format='json')
        response = self.client.post('/api/sections/', {'name': 'A', 'capacity': 30},
                                    format='json')
        self.assertEqual(response.status_code, 400)

    def test_class_grade_must_be_inside_stage_range(self):
        section = f.make_section(self.school, 'A')
        response = self.client.post('/api/classes/', {
            'label': '15-A', 'grade_number': 15, 'stage': self.stage.pk,
            'section': section.pk, 'capacity': 35}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('grade_number', response.data)

    def test_class_grade_section_unique_per_school(self):
        section = f.make_section(self.school, 'B')
        payload = {'label': '7-B', 'grade_number': 7, 'stage': self.stage.pk,
                   'section': section.pk, 'capacity': 35}
        self.assertEqual(self.client.post('/api/classes/', payload, format='json').status_code, 201)
        duplicate = self.client.post('/api/classes/', payload, format='json')
        self.assertEqual(duplicate.status_code, 400)

    def test_other_school_stage_is_rejected(self):
        other_stage = f.make_stage(self.other, name='الابتدائية')
        section = f.make_section(self.school, 'C')
        response = self.client.post('/api/classes/', {'label': '8-C', 'grade_number': 8,
                                                     'stage': other_stage.pk,
                                                     'section': section.pk, 'capacity': 30},
                                     format='json')
        self.assertEqual(response.status_code, 400)

    def test_enrolled_count_reflects_database(self):
        from schoolx.academics.models import Enrollment

        classroom = f.make_class(self.school, label='7-A')
        student = f.make_student(self.school, code='S-1')
        year = f.make_year(self.school)
        Enrollment.objects.create(school=self.school, student=student, school_class=classroom,
                                 academic_year=year, enrolled_on='2024-09-01')
        response = self.client.get(f'/api/classes/{classroom.pk}/')
        self.assertEqual(response.data['enrolled_count'], 1)
        self.assertEqual(response.data['students_capacity_left'], classroom.capacity - 1)

    def test_teaching_assignment_duplicate_rejected(self):
        teacher = f.make_staff(self.school)
        subject = Subject.objects.create(school=self.school, code='PHY', name='الفيزياء')
        classroom = f.make_class(self.school, label='12-A')
        year = f.make_year(self.school)
        payload = {'teacher': teacher.pk, 'subject': subject.pk, 'school_class': classroom.pk,
                   'academic_year': year.pk}
        self.assertEqual(self.client.post('/api/teaching-assignments/', payload,
                                         format='json').status_code, 201)
        self.assertEqual(self.client.post('/api/teaching-assignments/', payload,
                                         format='json').status_code, 400)
        self.assertEqual(TeachingAssignment.objects.count(), 1)

    def test_closed_academic_year_blocks_new_assignment(self):
        teacher = f.make_staff(self.school)
        subject = Subject.objects.create(school=self.school, code='SOC', name='الاجتماعيات')
        classroom = f.make_class(self.school, label='9-A')
        year = f.make_year(self.school, code='AY-OLD', status=AcademicYear.Status.CLOSED)
        response = self.client.post('/api/teaching-assignments/', {
            'teacher': teacher.pk, 'subject': subject.pk, 'school_class': classroom.pk,
            'academic_year': year.pk}, format='json')
        self.assertEqual(response.status_code, 400)


class QueryCountTests(TestCase):
    """قوائم الصفوف والشعب تُقرأ بجلبات مجمّعة — لا استعلام لكل سطر.

    الحدود مختارة بحيث تنكشف N+1 فوراً: عشرة أسطر تستعلم واحداً لكل سطر
    تتجاوز الحد المسموح بكثير.
    """

    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.year = f.make_year(self.school)
        self.user = f.make_user(email='qc@school.iq', school=self.school)
        f.grant(self.user, self.school, 'academic.view', 'academic.manage',
                'sx_students.view', 'sx_students.manage')
        self.client.post('/api/auth/login/', {'email': 'qc@school.iq',
                                             'password': 'Str0ng-Pass-2026'}, format='json')
        for i in range(10):
            classroom = f.make_class(self.school, grade=5 + i, section_name=f'S{i}',
                                     label=f'C{i}')
            student = f.make_student(self.school, code=f'Q{i}', full_name=f'طالب {i}')
            Enrollment.objects.create(school=self.school, student=student,
                                      school_class=classroom, academic_year=self.year,
                                      enrolled_on='2024-09-01', status='active')

    def _count(self, url):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        with CaptureQueriesContext(connection) as captured:
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200, response.content)
        return len(captured)

    def test_classes_list_query_count_does_not_grow_with_rows(self):
        """مقياس N+1: مضاعفة عدد الصفوف يجب ألا تزيد عدد الاستعلامات.

        حد ثابت (مثل ٦) كان يعاقب استعلامات الجلسة والمدرسة؛ الثابت الحقيقي هو
        أن الاستعلام لا يتغير مع حجم البيانات.
        """
        before = self._count('/api/classes/')
        for i in range(10):
            classroom = f.make_class(self.school, grade=1 + (i % 6), section_name=f'T{i}',
                                     label=f'D{i}')
            student = f.make_student(self.school, code=f'R{i}', full_name=f'طالب {i}')
            Enrollment.objects.create(school=self.school, student=student,
                                      school_class=classroom, academic_year=self.year,
                                      enrolled_on='2024-09-01', status='active')
        after = self._count('/api/classes/')
        self.assertEqual(after, before, f'{before} ثم {after} استعلاماً بعد مضاعفة الصفوف')
        row = self.client.get('/api/classes/').data['results'][0]
        self.assertEqual(row['enrolled_count'], 1)

    def test_sections_list_query_count_does_not_grow_with_rows(self):
        before = self._count('/api/sections/')
        for i in range(10):
            f.make_class(self.school, grade=3, section_name=f'U{i}', label=f'G{i}')
        after = self._count('/api/sections/')
        self.assertEqual(after, before, f'{before} ثم {after} استعلاماً بعد مضاعفة الشعب')
        self.assertIn('class_count', self.client.get('/api/sections/').data['results'][0])

    def test_annotated_lists_are_still_ordered(self):
        """التجميع يُلغي الترتيب الافتراضي — إن سقطت الاستعادة warns الترقيم."""
        import warnings as _warnings

        with _warnings.catch_warnings(record=True) as caught:
            _warnings.simplefilter('always')
            for url in ('/api/classes/', '/api/sections/'):
                self.assertEqual(self.client.get(url).status_code, 200, url)
        noisy = [w for w in caught if 'nconsistent' in str(w.message)]
        self.assertEqual(noisy, [], [str(w.message) for w in noisy])
