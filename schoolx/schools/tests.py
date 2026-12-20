"""اختبارات المدارس والسنون والمراحل — العزل بين المستأجرين وبوابة الكتابة."""
from django.test import TestCase
from rest_framework.test import APIClient

from schoolx.common import factories as f
from schoolx.schools.models import AcademicYear, School, Stage

PASSWORD = 'Str0ng-Pass-2026'


class SchoolApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.other = f.make_school(code='OTH', name='مدرسة أخرى')
        self.clerk = f.make_user(email='clerk@school.iq', school=self.school)
        f.grant(self.clerk, self.school, 'sx_schools.view', 'sx_students.view')
        self.client.post('/api/auth/login/', {'email': 'clerk@school.iq',
                                             'password': PASSWORD}, format='json')

    def test_list_contains_only_member_schools(self):
        response = self.client.get('/api/schools/')
        self.assertEqual(response.status_code, 200)
        codes = [s['code'] for s in response.data['results']]
        self.assertEqual(codes, [self.school.code])
        self.assertNotIn('OTH', codes)

    def test_other_school_detail_is_hidden(self):
        self.assertEqual(self.client.get(f'/api/schools/{self.other.pk}/').status_code, 404)

    def test_member_without_schools_manage_cannot_create(self):
        """fail-closed: schools.manage غير ممنوحة، فالكتابة تُرفض لا تُسمح."""
        response = self.client.post('/api/schools/',
                                    {'code': 'NEW', 'name': 'مدرسة جديدة'}, format='json')
        self.assertEqual(response.status_code, 403, response.content)

    def test_manage_holder_cannot_create_school_superuser_can(self):
        """الإنشاء محجوب للمدير العام حتى لصاحب schools.manage — لا انتساب لمدرسة بلا باب."""
        manager = f.make_user(email='boss@school.iq', school=self.school)
        f.grant(manager, self.school, 'sx_schools.view', 'sx_schools.manage')
        client = APIClient()
        client.post('/api/auth/login/', {'email': 'boss@school.iq',
                                         'password': PASSWORD}, format='json')
        blocked = client.post('/api/schools/', {'code': 'NEW1', 'name': 'مدرسة الرصافة'},
                              format='json')
        self.assertEqual(blocked.status_code, 403, blocked.content)
        self.assertFalse(School.objects.filter(code='NEW1').exists())

        manager.is_superuser = True
        manager.is_staff = True
        manager.save(update_fields=['is_superuser', 'is_staff'])
        created = client.post('/api/schools/', {'code': 'NEW1', 'name': 'مدرسة الرصافة'},
                              format='json')
        self.assertEqual(created.status_code, 201, created.content)
        self.assertTrue(School.objects.filter(code='NEW1').exists())

    def test_delete_requires_superuser(self):
        """الحذف يمسح كل ما يندرج تحته بالـCASCADE — محجوب لمن يملك المدرسة نفسها."""
        response = self.client.delete(f'/api/schools/{self.school.pk}/')
        self.assertEqual(response.status_code, 403)
        self.assertTrue(School.objects.filter(pk=self.school.pk).exists())

    def test_superuser_can_delete(self):
        root = f.make_user(email='root-del@school.iq')
        root.is_superuser = True
        root.is_staff = True
        root.save(update_fields=['is_superuser', 'is_staff'])
        client = APIClient()
        client.post('/api/auth/login/', {'email': 'root-del@school.iq',
                                        'password': PASSWORD}, format='json')
        client.post('/api/auth/school/', {'school_id': self.school.pk}, format='json')
        self.assertEqual(client.delete(f'/api/schools/{self.other.pk}/').status_code, 204)
        self.assertFalse(School.objects.filter(pk=self.other.pk).exists())


class AcademicYearTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.other = f.make_school(code='THIRD', name='مدرسة ثالثة')
        self.user = f.make_user(email='year@school.iq', school=self.school)
        f.grant(self.user, self.school, 'academic.view', 'academic.manage')
        self.client.post('/api/auth/login/', {'email': 'year@school.iq',
                                             'password': PASSWORD}, format='json')

    def test_foreign_school_year_is_not_listed(self):
        f.make_year(self.other, code='Y-OTHER')
        mine = f.make_year(self.school, code='Y-MINE')
        response = self.client.get('/api/academic-years/')
        codes = [y['code'] for y in response.data['results']]
        self.assertEqual(codes, [mine.code])

    def test_cannot_open_year_for_another_school(self):
        foreign = f.make_year(self.other, code='Y-FOREIGN')
        response = self.client.patch(f'/api/academic-years/{foreign.pk}/',
                                     {'status': AcademicYear.Status.CLOSED}, format='json')
        self.assertEqual(response.status_code, 404)

    def test_duplicate_code_per_school_allowed(self):
        f.make_year(self.school, code='SY-2025')
        response = self.client.post('/api/academic-years/',
                                    {'school': self.other.pk, 'code': 'SY-2025',
                                     'name': 'العام 2025', 'start_date': '2025-09-01',
                                     'end_date': '2026-06-30',
                                     'status': AcademicYear.Status.ACTIVE}, format='json')
        self.assertEqual(response.status_code, 400, response.content)

    def test_end_before_start_rejected(self):
        response = self.client.post('/api/academic-years/',
                                    {'school': self.school.pk,
                                     'code': 'BAD', 'name': 'عام خاطئ',
                                     'start_date': '2025-09-01', 'end_date': '2025-01-01',
                                     'status': AcademicYear.Status.PLANNED}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('end_date', response.data)


class StageTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.other = f.make_school(code='STGO', name='مدرسة المراحل')
        self.user = f.make_user(email='stage@school.iq', school=self.school)
        f.grant(self.user, self.school, 'academic.view', 'academic.manage')
        self.client.post('/api/auth/login/', {'email': 'stage@school.iq',
                                             'password': PASSWORD}, format='json')

    def test_stages_are_school_scoped(self):
        f.make_stage(self.school, name='الابتدائية')
        f.make_stage(self.other, name='الثانوية')
        response = self.client.get('/api/stages/')
        names = [s['name'] for s in response.data['results']]
        self.assertEqual(names, ['الابتدائية'])

    def test_foreign_stage_update_is_hidden(self):
        stage = f.make_stage(self.other, name='مرحلة غريبة')
        self.assertEqual(
            self.client.patch(f'/api/stages/{stage.pk}/', {'grade_from': 1}, format='json')
                .status_code, 404)
