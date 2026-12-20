"""اختبارات النقل والمكتبة والمخزون والمرافق والمقاصف والأرشيف على الخادم."""
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from schoolx.academics.models import Enrollment
from schoolx.common import factories as f
from schoolx.operations.models import BookCopy, Loan

OPS_CODES = ('transport.view', 'transport.manage', 'library.view', 'library.manage',
             'inventory.view', 'inventory.manage', 'facilities.view', 'facilities.manage',
             'cafeteria.view', 'cafeteria.manage', 'sx_comms.view', 'sx_comms.manage',
             'sx_students.view', 'academic.view', 'academic.manage')


class OpsTestMixin:
    """تجهيز موحد: مدرسة + مستخدم بكل رموز operations + جلسة مسجّلة."""

    def setUp(self):
        self.client = APIClient()
        self.school = f.make_school()
        self.user = f.make_user(email='ops@school.iq', school=self.school)
        f.grant(self.user, self.school, *OPS_CODES)
        self.client.post('/api/auth/login/', {'email': 'ops@school.iq',
                                              'password': 'Str0ng-Pass-2026'}, format='json')

    def post(self, path, data):
        return self.client.post(path, data, format='json')


class TransportTests(OpsTestMixin, TestCase):
    def make_bus(self, **overrides):
        data = {'code': 'B-1', 'plate_number': 'BGH-123', 'capacity': 40}
        data.update(overrides)
        return self.post('/api/buses/', data)

    def test_bus_crud_and_school_isolation(self):
        created = self.make_bus()
        self.assertEqual(created.status_code, 201, created.content)
        other = f.make_school(code='OPS2')
        from schoolx.operations.models import Bus
        Bus.objects.create(school=other, code='B-2', plate_number='BGH-999')
        listing = self.client.get('/api/buses/').data
        self.assertEqual(listing['count'], 1)
        self.assertEqual(listing['results'][0]['plate_number'], 'BGH-123')

    def test_route_rejects_expired_license_driver(self):
        bus = self.make_bus().data
        response = self.post('/api/drivers/', {
            'full_name': 'سائق منتهية', 'license_number': 'L-1',
            'license_expiry': '2020-01-01', 'phone': '07701112233'})
        self.assertEqual(response.status_code, 201, response.content)
        driver = response.data
        route = self.post('/api/transport-routes/', {
            'name': 'خط الصباح', 'bus': bus['id'], 'driver': driver['id'],
            'start_time': '07:00:00', 'end_time': '14:00:00'})
        self.assertEqual(route.status_code, 400, route.content)
        self.assertIn('driver', route.data)

    def test_stop_duplicate_sequence_rejected_and_scoped_by_route(self):
        bus = self.make_bus().data
        route = self.post('/api/transport-routes/', {
            'name': 'خط ١', 'bus': bus['id'],
            'start_time': '07:00:00', 'end_time': '14:00:00'}).data
        first = self.post('/api/transport-stops/',
                          {'route': route['id'], 'name': 'الموقف الأول', 'sequence': 1})
        self.assertEqual(first.status_code, 201, first.content)
        dup = self.post('/api/transport-stops/',
                        {'route': route['id'], 'name': 'موقف آخر', 'sequence': 1})
        self.assertEqual(dup.status_code, 400, dup.content)
        listing = self.client.get(f'/api/transport-stops/?route={route["id"]}')
        self.assertEqual(listing.data['count'], 1)

    def test_alert_send_is_idempotent_guarded(self):
        bus = self.make_bus().data
        alert = self.post('/api/transport-alerts/', {
            'bus': bus['id'], 'kind': 'delay', 'message': 'تأخير عشر دقائق'})
        self.assertEqual(alert.status_code, 201, alert.content)
        sent = self.client.post(f"/api/transport-alerts/{alert.data['id']}/send/", {})
        self.assertEqual(sent.status_code, 200, sent.content)
        self.assertIsNotNone(sent.data['sent_at'])
        again = self.client.post(f"/api/transport-alerts/{alert.data['id']}/send/", {})
        self.assertEqual(again.status_code, 409)

    def test_user_without_transport_permission_is_denied(self):
        plain = f.make_user(email='plain@school.iq', school=self.school)
        client = APIClient()
        client.post('/api/auth/login/', {'email': 'plain@school.iq',
                                         'password': 'Str0ng-Pass-2026'}, format='json')
        self.assertEqual(client.get('/api/buses/').status_code, 403)


class LibraryTests(OpsTestMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.book = self.post('/api/books/', {'title': 'مقدمة ابن خلدون'}).data
        self.copy = self.post('/api/book-copies/',
                              {'book': self.book['id'], 'barcode': 'BC-1'}).data

    def make_enrollment(self):
        year = f.make_year(self.school)
        classroom = f.make_class(self.school)
        student = f.make_student(self.school)
        return Enrollment.objects.create(school=self.school, student=student,
                                         school_class=classroom, academic_year=year,
                                         enrolled_on='2024-09-01', status='active')

    def test_book_list_annotates_copies(self):
        self.post('/api/book-copies/', {'book': self.book['id'], 'barcode': 'BC-2'})
        self.post('/api/book-copies/', {'book': self.book['id'], 'barcode': 'BC-3',
                                        'status': BookCopy.Status.LOST})
        row = next(r for r in self.client.get('/api/books/').data['results']
                   if r['id'] == self.book['id'])
        self.assertEqual((row['total_copies'], row['available_copies']), (3, 2))

    def test_duplicate_barcode_rejected(self):
        response = self.post('/api/book-copies/', {'book': self.book['id'], 'barcode': 'BC-1'})
        self.assertEqual(response.status_code, 400)

    def test_loan_lifecycle_open_then_close(self):
        enrollment = self.make_enrollment()
        loan = self.post('/api/library-loans/', {
            'copy': self.copy['id'], 'borrower_type': 'student',
            'enrollment': enrollment.pk, 'borrowed_on': str(timezone.localdate()),
            'due_date': '2099-01-01'})
        self.assertEqual(loan.status_code, 201, loan.content)
        self.copy_refreshed = BookCopy.objects.get(pk=self.copy['id'])
        self.assertEqual(self.copy_refreshed.status, BookCopy.Status.BORROWED)

        edit = self.client.patch(f"/api/book-copies/{self.copy['id']}/",
                                 {'barcode': 'BC-X'}, format='json')
        self.assertEqual(edit.status_code, 400, edit.content)

        closed = self.client.post(f"/api/library-loans/{loan.data['id']}/close/", {})
        self.assertEqual(closed.status_code, 200, closed.content)
        self.assertEqual(Loan.objects.get(pk=loan.data['id']).returned_on,
                         timezone.localdate())
        self.copy_refreshed.refresh_from_db()
        self.assertEqual(self.copy_refreshed.status, BookCopy.Status.AVAILABLE)

        again = self.client.post(f"/api/library-loans/{loan.data['id']}/close/", {})
        self.assertEqual(again.status_code, 409)

    def test_loan_borrowed_copy_cannot_be_lent_twice(self):
        enrollment = self.make_enrollment()
        data = {'copy': self.copy['id'], 'borrower_type': 'student',
                'enrollment': enrollment.pk, 'borrowed_on': str(timezone.localdate()),
                'due_date': '2099-01-01'}
        self.assertEqual(self.post('/api/library-loans/', data).status_code, 201)
        second = self.post('/api/library-loans/', data)
        self.assertEqual(second.status_code, 400)
        self.assertIn('copy', second.data)


class InventoryFacilityCafeteriaTests(OpsTestMixin, TestCase):
    def test_quantity_changes_only_via_movements(self):
        item = self.post('/api/inventory-items/',
                         {'name': 'قرطاسية', 'sku': 'SKU-1'}).data
        direct = self.client.patch(f"/api/inventory-items/{item['id']}/",
                                   {'quantity': 50}, format='json')
        self.assertEqual(direct.status_code, 400)
        movement = self.post('/api/stock-movements/',
                             {'item': item['id'], 'kind': 'in', 'quantity': 50})
        self.assertEqual(movement.status_code, 201, movement.content)
        row = self.client.get(f"/api/inventory-items/{item['id']}/").data
        self.assertEqual(row['quantity'], 50)

    def test_out_movement_cannot_exceed_stock(self):
        item = self.post('/api/inventory-items/',
                         {'name': 'سبورة', 'sku': 'SKU-2', }).data
        self.post('/api/stock-movements/', {'item': item['id'], 'kind': 'in', 'quantity': 3})
        response = self.post('/api/stock-movements/',
                             {'item': item['id'], 'kind': 'out', 'quantity': 9})
        self.assertEqual(response.status_code, 400)

    def test_movements_are_immutable(self):
        item = self.post('/api/inventory-items/', {'name': 'دفتر', 'sku': 'SKU-3'}).data
        movement = self.post('/api/stock-movements/',
                             {'item': item['id'], 'kind': 'in', 'quantity': 2}).data
        self.assertEqual(self.client.delete(f"/api/stock-movements/{movement['id']}/")
                         .status_code, 405)

    def test_stock_filter_matches_model_status(self):
        """صفحة المخزون تُفلتر بالحالة على الخادم — التصفية بعد الترقيم تُظهر أرقاماً كاذبة."""
        out_item = self.post('/api/inventory-items/',
                             {'name': 'راحت', 'sku': 'SKU-4', 'reorder_point': 5}).data
        low = self.post('/api/inventory-items/',
                        {'name': 'شحيح', 'sku': 'SKU-5', 'reorder_point': 5}).data
        stocked = self.post('/api/inventory-items/',
                            {'name': 'وفير', 'sku': 'SKU-6', 'reorder_point': 5}).data
        self.post('/api/stock-movements/', {'item': low['id'], 'kind': 'in', 'quantity': 2})
        self.post('/api/stock-movements/', {'item': stocked['id'], 'kind': 'in', 'quantity': 50})

        def ids(**params):
            return sorted(r['id'] for r in
                          self.client.get('/api/inventory-items/', params).data['results'])

        self.assertEqual(ids(stock='out'), [out_item['id']])
        self.assertEqual(ids(stock='low'), [low['id']])
        self.assertEqual(ids(stock='normal'), [stocked['id']])
        self.assertEqual(self.client.get('/api/inventory-items/',
                                         {'stock': 'normal'}).data['count'], 1)
        row = self.client.get(f"/api/inventory-items/{stocked['id']}/").data
        self.assertEqual(row['stock_status'], 'normal')
        self.assertEqual(row['available_quantity'], 50)

    def test_booking_conflict_and_past_date(self):
        facility = self.post('/api/facilities/',
                             {'name': 'قاعة النشاط', 'kind': 'hall'}).data
        future = '2099-01-01'
        first = self.post('/api/facility-bookings/', {
            'facility': facility['id'], 'title': 'اجتماع', 'date': future,
            'start_time': '09:00:00', 'end_time': '10:00:00'})
        self.assertEqual(first.status_code, 201, first.content)
        overlap = self.post('/api/facility-bookings/', {
            'facility': facility['id'], 'title': 'تدريب', 'date': future,
            'start_time': '09:30:00', 'end_time': '10:30:00'})
        self.assertEqual(overlap.status_code, 400)
        past = self.post('/api/facility-bookings/', {
            'facility': facility['id'], 'title': 'قديم', 'date': '2001-01-01',
            'start_time': '09:00:00', 'end_time': '10:00:00'})
        self.assertEqual(past.status_code, 400)

    def test_sale_copies_price_from_meal(self):
        meal = self.post('/api/meals/',
                         {'name': 'كبة', 'category': 'lunch', 'price': '2.50'}).data
        student = f.make_student(self.school)
        sale = self.post('/api/cafeteria-sales/',
                         {'meal': meal['id'], 'student': student.pk, 'quantity': 2})
        self.assertEqual(sale.status_code, 201, sale.content)
        self.assertEqual(str(sale.data['unit_price']), '2.50')
        self.assertEqual(str(sale.data['total']), '5.00')

    def test_archive_document_requires_file_or_url(self):
        missing = self.post('/api/archive-documents/',
                            {'title': 'بلا مرفق', 'year': 2024})
        self.assertEqual(missing.status_code, 400)
        linked = self.post('/api/archive-documents/', {
            'title': 'تقرير', 'year': 2024, 'external_url': 'https://example.com/r.pdf'})
        self.assertEqual(linked.status_code, 201, linked.content)


class ArchiveUploadGuardTests(OpsTestMixin, TestCase):
    """رفع الأرشيف: الامتداد والحجم يُفحصان على الخادم قبل لمس القرص."""

    def upload(self, name, body, content_type='application/octet-stream'):
        from django.core.files.uploadedfile import SimpleUploadedFile

        file = SimpleUploadedFile(name, body, content_type=content_type)
        return self.client.post('/api/archive-documents/',
                                {'title': 'وثيقة', 'year': 2024, 'file': file},
                                format='multipart')

    def test_allowed_extension_accepted_and_sized_server_side(self):
        response = self.upload('report.pdf', b'%PDF-1.4 hi', 'application/pdf')
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.data['file_name'], 'report.pdf')
        self.assertEqual(response.data['file_size'], len(b'%PDF-1.4 hi'))

    def test_executable_or_html_extension_rejected(self):
        for name in ('shell.html', 'payload.EXE', 'evil.svg'):
            response = self.upload(name, b'x' * 10)
            self.assertEqual(response.status_code, 400, f'{name}: {response.content}')

    def test_oversized_file_rejected(self):
        from schoolx.operations import serializers as ops_serializers

        payload = b'x' * (ops_serializers.ARCHIVE_MAX_UPLOAD_BYTES + 1)
        response = self.upload('big.pdf', payload)
        self.assertEqual(response.status_code, 400, response.content)
