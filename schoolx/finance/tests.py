"""اختبارات الرسوم: التوليد الجماعي وحارس تجاوز المستحق."""
from datetime import date

from django.test import TestCase
from rest_framework.test import APIClient

from schoolx.academics.models import Enrollment
from schoolx.common import factories as f
from schoolx.finance.models import Installment, StudentFee


class FeeBulkGenerateTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.user = f.make_user(email='fin@school.iq', school=self.school)
        f.grant(self.user, self.school, 'sx_finance.view', 'sx_finance.manage',
                'academic.view', 'academic.manage')
        self.client.post('/api/auth/login/', {'email': 'fin@school.iq',
                                              'password': 'Str0ng-Pass-2026'}, format='json')
        self.year = f.make_year(self.school)
        self.classroom = f.make_class(self.school)
        self.enrollments = []
        for index in range(1, 4):
            student = f.make_student(self.school, code=f'ST-{index:04d}',
                                     full_name=f'طالب {index}')
            self.enrollments.append(Enrollment.objects.create(
                school=self.school, student=student, school_class=self.classroom,
                academic_year=self.year, enrolled_on=date(2024, 9, 1)))

    def post_bulk(self, **overrides):
        data = {'total_amount': '300000.00', 'school_class': self.classroom.pk,
                'academic_year': self.year.pk, 'installment_count': 3}
        data.update(overrides)
        return self.client.post('/api/fees/bulk-generate/', data, format='json')

    def test_creates_fees_with_remainder_on_last_installment(self):
        response = self.post_bulk(total_amount='300001.00')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(StudentFee.objects.filter(school=self.school).count(), 3)
        amounts = [str(row.amount) for row in
                   StudentFee.objects.get(enrollment=self.enrollments[0])
                   .installments.order_by('sequence')]
        self.assertEqual(amounts, ['100000.33', '100000.33', '100000.34'])

    def test_skips_enrollments_that_already_have_fees(self):
        StudentFee.objects.create(school=self.school, enrollment=self.enrollments[0],
                                  total_amount=100000)
        response = self.post_bulk()
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.data['created'], 2)

    def test_rejects_discount_above_total(self):
        response = self.post_bulk(discount='400000.00')
        self.assertEqual(response.status_code, 400)
        self.assertIn('discount', response.data)

    def test_forbidden_without_finance_manage(self):
        plain = f.make_user(email='plain@school.iq', school=self.school)
        f.grant(plain, self.school, 'sx_students.view')
        client = APIClient()
        client.post('/api/auth/login/', {'email': 'plain@school.iq',
                                         'password': 'Str0ng-Pass-2026'}, format='json')
        response = client.post('/api/fees/bulk-generate/',
                               {'total_amount': '10000.00'}, format='json')
        self.assertEqual(response.status_code, 403)
