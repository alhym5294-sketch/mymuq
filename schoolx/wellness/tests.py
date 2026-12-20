"""اختبارات الصحة والسلوك: بوابتا صلاحية منفصلتان، عزل مدرسي، وأرقام من الخادم."""
from datetime import date

from django.test import TestCase
from rest_framework.test import APIClient

from schoolx.common import factories as f
from schoolx.students.models import Guardian
from schoolx.wellness.models import (BehaviorCertificate, BehaviorIncident, BehaviorProfile,
                                  GuardianNotification, HealthRecord, HealthVisit)

PASSWORD = 'Str0ng-Pass-2026'


class WellnessClientMixin:
    def login(self, email, *codes):
        self.client = APIClient()
        self.user = f.make_user(email=email, school=self.school)
        f.grant(self.user, self.school, *codes)
        response = self.client.post('/api/auth/login/',
                                    {'email': email, 'password': PASSWORD}, format='json')
        self.assertEqual(response.status_code, 200, response.content)


class HealthAccessTests(WellnessClientMixin, TestCase):
    def setUp(self):
        self.school = f.make_school()
        self.other = f.make_school(code='WNOTH', name='مدرسة أخرى')
        self.student = f.make_student(self.school)
        self.login('nurse@school.iq', 'health.view', 'health.manage')

    def _record(self, **kwargs):
        data = {'student': self.student.pk, 'blood_type': 'O+', 'allergies': '',
                'chronic_conditions': '', 'height_cm': '145.0', 'weight_kg': '38.0'}
        data.update(kwargs)
        return data

    def test_health_view_does_not_open_behavior(self):
        """صلاحية الصحة لا تفتح السلوك — وحدتان منفصلتان عن قصد."""
        reader = APIClient()
        user = f.make_user(email='clerk@school.iq', school=self.school)
        f.grant(user, self.school, 'health.view')
        reader.post('/api/auth/login/', {'email': 'clerk@school.iq',
                                         'password': PASSWORD}, format='json')
        self.assertEqual(reader.get('/api/health-records/').status_code, 200)
        self.assertEqual(reader.get('/api/behavior-incidents/').status_code, 403)

    def test_foreign_student_is_rejected(self):
        foreign = f.make_student(self.other, code='ST-X', full_name='طالب مدرسة أخرى',
                                 primary_phone='07701999999')
        response = self.client.post('/api/health-records/', self._record(student=foreign.pk),
                                    format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('student', response.data)

    def test_one_record_per_student(self):
        self.assertEqual(self.client.post('/api/health-records/', self._record(),
                                          format='json').status_code, 201)
        response = self.client.post('/api/health-records/', self._record(), format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('student', response.data)

    def test_alerts_and_bmi_are_computed_on_server(self):
        response = self.client.post('/api/health-records/',
                                    self._record(allergies='حبوب اللقاح'), format='json')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertTrue(response.data['has_alerts'])
        self.assertAlmostEqual(response.data['bmi'], 18.1, places=1)
        # محاولة تمرير has_alerts مزوّرة تُتجاهل: الحقل للقراءة فقط
        record_id = response.data['id']
        patched = self.client.patch(f'/api/health-records/{record_id}/',
                                    {'has_alerts': False, 'bmi': 99}, format='json')
        self.assertEqual(patched.status_code, 200, patched.content)
        self.assertTrue(patched.data['has_alerts'])
        self.assertAlmostEqual(patched.data['bmi'], 18.1, places=1)

    def test_none_allergy_text_is_not_an_alert(self):
        response = self.client.post('/api/health-records/',
                                    self._record(allergies='None', chronic_conditions='لا شيء'),
                                    format='json')
        self.assertFalse(response.data['has_alerts'])

    def test_delete_archives_record(self):
        created = self.client.post('/api/health-records/', self._record(), format='json')
        self.assertEqual(
            self.client.delete(f"/api/health-records/{created.data['id']}/").status_code, 204)
        self.assertTrue(HealthRecord.objects.get(pk=created.data['id']).is_archived)

    def test_followup_before_visit_rejected(self):
        response = self.client.post('/api/health-visits/',
                                    {'student': self.student.pk, 'kind': 'illness',
                                     'visit_date': '2025-01-12',
                                     'follow_up_date': '2025-01-01'}, format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('follow_up_date', response.data)


class BehaviorTests(WellnessClientMixin, TestCase):
    def setUp(self):
        self.school = f.make_school()
        self.student = f.make_student(self.school)
        self.login('counselor@school.iq', 'behavior.view', 'behavior.manage')

    def _incident(self, **kwargs):
        data = {'student': self.student.pk, 'type': 'positive', 'category': 'help',
                'points': 5, 'date': '2025-01-15', 'description': 'ساعدت زميلاً'}
        data.update(kwargs)
        return data

    def test_positive_incident_with_negative_points_rejected(self):
        response = self.client.post('/api/behavior-incidents/', self._incident(points=-5),
                                    format='json')
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn('points', response.data)

    def test_negative_incident_with_positive_points_rejected(self):
        response = self.client.post('/api/behavior-incidents/',
                                    self._incident(type='negative', points=3), format='json')
        self.assertEqual(response.status_code, 400, response.content)

    def test_zero_points_rejected(self):
        response = self.client.post('/api/behavior-incidents/', self._incident(points=0),
                                    format='json')
        self.assertEqual(response.status_code, 400, response.content)

    def test_profile_totals_and_level_come_from_incidents(self):
        """المجموع يُجمَّع من الحوادث: لا طريق لتزوير مستوى عبر حقول اللوحة."""
        profile = BehaviorProfile.objects.create(school=self.school, student=self.student)
        for points in (20, 15, 10):
            response = self.client.post('/api/behavior-incidents/',
                                        self._incident(points=points), format='json')
            self.assertEqual(response.status_code, 201, response.content)
        self.client.post('/api/behavior-incidents/',
                         self._incident(type='negative', points=-5), format='json')
        data = self.client.get(f'/api/behavior-profiles/{profile.pk}/').data
        self.assertEqual(data['positive_points'], 45)
        self.assertEqual(data['negative_points'], -5)
        self.assertEqual(data['total_points'], 40)
        self.assertEqual(data['level'], 'gold')

    def test_certificate_issuer_comes_from_session(self):
        impostor = f.make_user(email='impostor@school.iq', school=self.school)
        response = self.client.post('/api/behavior-certificates/',
                                    {'student': self.student.pk, 'type': 'excellent',
                                     'issue_date': '2025-01-10',
                                     'issued_by': impostor.pk}, format='json')
        self.assertEqual(response.status_code, 201, response.content)
        certificate = BehaviorCertificate.objects.get(pk=response.data['id'])
        self.assertEqual(certificate.issued_by_id, self.user.pk)

    def test_notification_sent_date_stamped_by_server(self):
        guardian = Guardian.objects.create(school=self.school, full_name='حسن علي',
                                           relation='أب', phone='07701112233')
        response = self.client.post('/api/guardian-notifications/',
                                    {'student': self.student.pk, 'guardian': guardian.pk,
                                     'type': 'negative', 'message': 'تأخر عن الحصة',
                                     'method': 'sms'}, format='json')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(GuardianNotification.objects.get(pk=response.data['id']).sent_date,
                         date.today())

    def test_incidents_are_scoped_to_school(self):
        other_student = f.make_student(self.school, code='ST-2', full_name='طالب ثانٍ',
                                       primary_phone='07701222333')
        foreign_school = f.make_school(code='WN2', name='مدرسة السلوك')
        f.make_student(foreign_school, code='ST-9', full_name='أجنبي',
                       primary_phone='07701888999')
        self.client.post('/api/behavior-incidents/', self._incident(), format='json')
        self.client.post('/api/behavior-incidents/',
                         self._incident(student=other_student.pk), format='json')
        response = self.client.get(f'/api/behavior-incidents/?student={other_student.pk}')
        self.assertEqual(len(response.data['results']), 1)


class WellnessIsolationTests(WellnessClientMixin, TestCase):
    def setUp(self):
        self.school = f.make_school()
        self.other = f.make_school(code='ISO2', name='مدرسة العزل')
        self.login('iso@school.iq', 'health.view', 'health.manage',
                   'behavior.view', 'behavior.manage')

    def test_foreign_visit_detail_is_hidden(self):
        foreign_student = f.make_student(self.other, code='ST-F', full_name='طالبة أخرى',
                                         primary_phone='07701555666')
        visit = HealthVisit.objects.create(school=self.other, student=foreign_student,
                                           visit_date=date(2025, 1, 1))
        self.assertEqual(self.client.get(f'/api/health-visits/{visit.pk}/').status_code, 404)
