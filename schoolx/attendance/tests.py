"""اختبارات حضور الطلاب: الفردي والدفعي والمؤشرات."""
from unittest import mock

from django.db import IntegrityError
from django.test import TestCase
from rest_framework.test import APIClient

from schoolx.academics.models import Enrollment
from schoolx.attendance.models import AttendanceEntry
from schoolx.common import factories as f


class AttendanceApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.year = f.make_year(self.school)
        self.classroom = f.make_class(self.school, label='7-A')
        self.period = f.make_period(self.school)
        self.student = f.make_student(self.school, code='S-1')
        self.enrollment = Enrollment.objects.create(
            school=self.school, student=self.student, school_class=self.classroom,
            academic_year=self.year, enrolled_on='2024-09-01', status='active')
        self.user = f.make_user(email='att@school.iq', school=self.school)
        f.grant(self.user, self.school, 'sx_attendance.view', 'sx_attendance.manage')
        self.client.post('/api/auth/login/', {'email': 'att@school.iq',
                                             'password': 'Str0ng-Pass-2026'}, format='json')

    def test_create_single_entry(self):
        response = self.client.post('/api/attendance-entries/', {
            'academic_year': self.year.pk, 'enrollment': self.enrollment.pk,
            'date': '2025-05-04', 'period': self.period.pk, 'status': 'present'}, format='json')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(AttendanceEntry.objects.count(), 1)
        self.assertEqual(response.data['student_code'], 'S-1')
        self.assertEqual(response.data['class_label'], '7-A')

    def test_duplicate_slot_rejected(self):
        data = {'academic_year': self.year.pk, 'enrollment': self.enrollment.pk,
                'date': '2025-05-04', 'period': self.period.pk, 'status': 'present'}
        self.client.post('/api/attendance-entries/', data, format='json')
        response = self.client.post('/api/attendance-entries/', data, format='json')
        self.assertEqual(response.status_code, 400)

    def test_future_date_rejected(self):
        response = self.client.post('/api/attendance-entries/', {
            'academic_year': self.year.pk, 'enrollment': self.enrollment.pk,
            'date': '2099-01-01', 'status': 'present'}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_unknown_status_rejected(self):
        response = self.client.post('/api/attendance-entries/', {
            'academic_year': self.year.pk, 'enrollment': self.enrollment.pk,
            'date': '2025-05-04', 'status': 'sick-leave?'}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_bulk_creates_then_updates(self):
        second = f.make_student(self.school, code='S-2')
        other = Enrollment.objects.create(school=self.school, student=second,
                                         school_class=self.classroom, academic_year=self.year,
                                         enrolled_on='2024-09-01', status='active')
        payload = {'academic_year': self.year.pk, 'date': '2025-05-04',
                   'period': self.period.pk,
                   'entries': [{'enrollment': self.enrollment.pk, 'status': 'present'},
                               {'enrollment': other.pk, 'status': 'absent'}]}
        created = self.client.post('/api/attendance-entries/bulk/', payload, format='json')
        self.assertEqual(created.status_code, 201, created.content)
        self.assertEqual(created.data['created'], 2)

        payload['entries'][0]['status'] = 'late'
        updated = self.client.post('/api/attendance-entries/bulk/', payload, format='json')
        self.assertEqual(updated.status_code, 200, updated.content)
        self.assertEqual(updated.data['created'], 0)
        self.assertEqual(updated.data['updated'], 2)
        self.assertEqual(AttendanceEntry.objects.count(), 2)
        self.assertEqual(AttendanceEntry.objects.get(enrollment=self.enrollment).status, 'late')

    def test_bulk_rejects_foreign_enrollment(self):
        other_school = f.make_school(code='OTHER')
        outsider = f.make_student(other_school, code='X-1')
        response = self.client.post('/api/attendance-entries/bulk/', {
            'academic_year': self.year.pk, 'date': '2025-05-04',
            'entries': [{'enrollment': outsider.pk, 'status': 'present'}]}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(AttendanceEntry.objects.count(), 0)

    def test_bulk_rejects_duplicate_enrollments(self):
        response = self.client.post('/api/attendance-entries/bulk/', {
            'academic_year': self.year.pk, 'date': '2025-05-04',
            'entries': [{'enrollment': self.enrollment.pk, 'status': 'present'},
                        {'enrollment': self.enrollment.pk, 'status': 'absent'}]}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_summary_counts_on_server(self):
        for code, status in (('S-1', 'present'), ('S-2', 'absent')):
            student = f.make_student(self.school, code=code) if code != 'S-1' else self.student
            enrollment = self.enrollment if code == 'S-1' else Enrollment.objects.create(
                school=self.school, student=student, school_class=self.classroom,
                academic_year=self.year, enrolled_on='2024-09-01', status='active')
            AttendanceEntry.objects.create(school=self.school, enrollment=enrollment,
                                           academic_year=self.year, date='2025-05-04',
                                           status=status)
        response = self.client.get('/api/attendance-entries/summary/?date=2025-05-04')
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.data['total'], 2)
        self.assertEqual(response.data['byStatus']['present'], 1)
        self.assertEqual(response.data['rate'], 50.0)

    def test_read_only_user_cannot_write(self):
        reader = f.make_user(email='reader@school.iq', school=self.school)
        f.grant(reader, self.school, 'sx_attendance.view')
        client = APIClient()
        client.post('/api/auth/login/', {'email': 'reader@school.iq',
                                        'password': 'Str0ng-Pass-2026'}, format='json')
        self.assertEqual(client.get('/api/attendance-entries/').status_code, 200)
        self.assertEqual(client.post('/api/attendance-entries/', {
            'academic_year': self.year.pk, 'enrollment': self.enrollment.pk,
            'date': '2025-05-04', 'status': 'present'}, format='json').status_code, 403)

    def test_bulk_race_returns_409_and_rolls_back(self):
        """يحاكي سباق كتابة: القيد الفريد يرفع IntegrityError في مواجهة الدفعة.

        النتيجة المطلوبة 409 لا 500، ولا يبقى أي نصف دفعة محفوظاً.
        """
        payload = {'academic_year': self.year.pk, 'date': '2025-05-04',
                   'period': self.period.pk,
                   'entries': [{'enrollment': self.enrollment.pk, 'status': 'present'}]}
        with mock.patch.object(AttendanceEntry.objects, 'update_or_create',
                               side_effect=IntegrityError('unique slot')):
            response = self.client.post('/api/attendance-entries/bulk/', payload, format='json')
        self.assertEqual(response.status_code, 409, response.content)
        self.assertEqual(AttendanceEntry.objects.count(), 0)
