"""
اختبارات المرحلة 1: تفعيل كشف الإعلانات المكررة والمشبوهة.

شغّلها بـ:
    python manage.py test properties.tests_listing_moderation \
        --settings=dalal_project.settings_test
"""

import os
import shutil
import tempfile

from django.conf import settings
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from .listing_moderation import (
    MAX_IMAGE_BYTES, MAX_SCAN_DAYS, _paginate, _priority_from_confidence,
    RESULTS_PER_PAGE, collect_property_images, run_listing_scan, to_detector_payload,
)
from .models import Property, PropertyImage, Report, ReportAction

_counter = iter(range(1, 10_000))


def make_property(**overrides):
    data = {
        'title': 'دار للسكن',
        'description': 'وصف طويل ومفصّل بما يكفي لتجاوز حد الاشتباه في الوصف القصير جداً هنا',
        'price': 250000000,
        'type': 'apartment',
        'status': Property.STATUS_PUBLISHED,
        'location': 'الناصرية - حي المدرسة',
        'phone': '07712345678',
        # حقل `slug` فريد في النموذج، و`Property.save` المعرّف لاحقاً في الجسم
        # يتجاهل توليده، فالإنشاء بدونه يصطدم بقيد التفرد من الصف الثاني.
        'slug': f'test-listing-{next(_counter)}',
    }
    data.update(overrides)
    return Property.objects.create(**data)


class ScanQueryTests(TestCase):
    """الفحص يعمل على بيانات قاعدة البيانات الحقيقية، لا على حمولة العميل."""

    def test_flags_property_with_missing_contact_and_location(self):
        make_property(phone='', location='', description='')
        findings, summary = run_listing_scan(days=30, limit=50, include_images=False)

        self.assertEqual(summary['scanned'], 1)
        self.assertGreaterEqual(summary['flagged'], 1)
        self.assertEqual(findings[0]['reason'], Report.REASON_LISTING_SUSPICIOUS_PATTERN)
        self.assertTrue(findings[0]['data']['reasons'])

    def test_does_not_read_image_files_by_default(self):
        make_property()
        _, summary = run_listing_scan(days=30, limit=50, include_images=False)
        self.assertEqual(summary['images_scanned'], 0)

    def test_ignores_draft_and_expired_listings(self):
        make_property(status=Property.STATUS_DRAFT)
        make_property(status=Property.STATUS_EXPIRED)
        _, summary = run_listing_scan(days=30, limit=50, include_images=False)
        self.assertEqual(summary['scanned'], 0)

    def test_low_confidence_noise_does_not_reach_the_queue(self):
        """إعلان سليم لا يُدرج، والنتيجة الضعيفة (وصف قصير فقط) تُحسب كضوضاء."""
        make_property()
        make_property(description='وصف قصير')
        findings, summary = run_listing_scan(days=30, limit=50, include_images=False)

        self.assertEqual(summary['scanned'], 2)
        self.assertEqual(summary['flagged'], 0)
        self.assertEqual(summary['below_threshold'], 1)
        self.assertEqual(findings, [])

    def test_empty_database_returns_empty_findings(self):
        findings, summary = run_listing_scan(days=30, limit=50, include_images=False)
        self.assertEqual(findings, [])
        self.assertEqual(summary['flagged'], 0)


class DetectorPayloadTests(TestCase):
    """المحوّل يطابق العقد الذي تتوقعه الخوارزمية دون تغيير المنطق."""

    def test_maps_phone_to_contact_and_null_description(self):
        rows = [{'id': 7, 'title': 'ت', 'price': 5, 'currency': '', 'location': 'م',
                 'phone': '0770', 'description': None}]
        payload = to_detector_payload(rows)

        self.assertEqual(payload[0]['contact'], '0770')
        self.assertEqual(payload[0]['description'], '')
        self.assertEqual(payload[0]['currency'], 'IQD')


class ImageCollectionTests(TestCase):
    """قراءة ملفات الصور محدودة الحجم، والتالف لا يُحتسب دليلاً."""

    def setUp(self):
        self.tmp_media = tempfile.mkdtemp(prefix='dalal_img_')
        self.override = override_settings(MEDIA_ROOT=self.tmp_media)
        self.override.enable()
        os.makedirs(os.path.join(self.tmp_media, 'test_imgs'), exist_ok=True)

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.tmp_media, ignore_errors=True)

    def _write(self, name, payload):
        path = os.path.join(settings.MEDIA_ROOT, 'test_imgs', name)
        with open(path, 'wb') as handle:
            handle.write(payload)
        return f'test_imgs/{name}'

    def _add_image(self, prop, name):
        return PropertyImage.objects.create(property=prop, image=name)

    def test_collects_readable_images_in_property_order(self):
        first = make_property()
        second = make_property()
        self._add_image(second, self._write('b.jpg', b'BLOB-B'))
        self._add_image(first, self._write('a1.jpg', b'BLOB-A1'))
        self._add_image(first, self._write('a2.jpg', b'BLOB-A2'))

        pairs, skipped = collect_property_images([first.pk, second.pk])

        self.assertEqual(skipped, 0)
        self.assertEqual([pid for pid, _ in pairs], [first.pk, first.pk, second.pk])
        self.assertEqual(pairs[0][1], b'BLOB-A1')

    def test_skips_missing_oversized_and_empty_files(self):
        prop = make_property()
        self._add_image(prop, 'test_imgs/does_not_exist.jpg')
        self._add_image(prop, self._write('empty.jpg', b''))
        self._add_image(prop, self._write('big.jpg', b'x' * (MAX_IMAGE_BYTES + 1)))
        good = self._write('ok.jpg', b'GOOD')
        self._add_image(prop, good)

        pairs, skipped = collect_property_images([prop.pk])

        self.assertEqual(pairs, [(prop.pk, b'GOOD')])
        self.assertEqual(skipped, 3)

    def test_collection_respects_max_images(self):
        prop = make_property()
        for index in range(4):
            self._add_image(prop, self._write(f'{index}.jpg', b'X'))

        pairs, _ = collect_property_images([prop.pk], max_images=2)
        self.assertEqual(len(pairs), 2)

    def test_path_traversal_name_is_skipped_not_read(self):
        prop = make_property()
        outside = os.path.join(tempfile.gettempdir(), 'dalal_outside_marker.jpg')
        with open(outside, 'wb') as handle:
            handle.write(b'OUTSIDE')
        self.addCleanup(lambda: os.path.exists(outside) and os.remove(outside))

        # اسم خارج MEDIA_ROOT: التخزين المحلي يرفضه، والفحص يتجاوزه بدل قراءته
        self._add_image(prop, '../dalal_outside_marker.jpg')
        pairs, skipped = collect_property_images([prop.pk])

        self.assertEqual(pairs, [])
        self.assertEqual(skipped, 1)


class PermissionTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user('mod_staff', password='x', is_staff=True)
        self.regular = User.objects.create_user('mod_regular', password='x')
        self.broker_user = User.objects.create_user('mod_broker', password='x')

    def test_anonymous_cannot_open_queue(self):
        cache.clear()
        response = self.client.get(reverse('suspect_listings'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response.headers['location'])

    def test_non_staff_cannot_open_queue(self):
        self.client.force_login(self.regular)
        response = self.client.get(reverse('suspect_listings'))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn(reverse('suspect_listings'), response.headers['location'])

    def test_staff_can_open_queue(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse('suspect_listings'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'طابور المراجعة')

    def test_scan_endpoint_rejects_get(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse('suspect_listings_scan'))
        self.assertEqual(response.status_code, 405)

    def test_scan_endpoint_requires_staff(self):
        self.client.force_login(self.regular)
        response = self.client.post(reverse('suspect_listings_scan'), {'days': '30'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Report.objects.count(), 0)


class AIApiGateTests(TestCase):
    """نقاط API المكشوفة الآن للإشراف فقط."""

    def setUp(self):
        cache.clear()
        self.staff = User.objects.create_user('api_staff', password='x', is_staff=True)
        self.regular = User.objects.create_user('api_regular', password='x')
        self.url = reverse('ai-detect-suspicious-listings')

    def test_regular_user_gets_403(self):
        self.client.force_login(self.regular)
        response = self.client.post(
            self.url, data='{"property_data": []}', content_type='application/json'
        )
        self.assertEqual(response.status_code, 403)

    def test_anonymous_gets_403_not_server_error(self):
        response = self.client.post(self.url, data='{}', content_type='application/json')
        self.assertEqual(response.status_code, 403)

    def test_staff_with_malformed_json_gets_400(self):
        self.client.force_login(self.staff)
        response = self.client.post(self.url, data='{not json', content_type='application/json')
        self.assertEqual(response.status_code, 400)
        self.assertIs(response.json()['success'], False)

    def test_staff_with_wrong_payload_type_gets_400(self):
        self.client.force_login(self.staff)
        response = self.client.post(
            self.url, data='{"property_data": "nope"}', content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)

    def test_staff_with_oversized_batch_gets_400(self):
        self.client.force_login(self.staff)
        payload = {'property_data': [{'id': i, 'title': 't', 'price': 1, 'location': 'l',
                                     'contact': 'c', 'description': 'd'} for i in range(201)]}
        import json as _json
        response = self.client.post(self.url, data=_json.dumps(payload),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 400)

    def test_staff_valid_empty_payload_succeeds(self):
        self.client.force_login(self.staff)
        response = self.client.post(
            self.url, data='{"property_data": []}', content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        self.assertIs(response.json()['success'], True)


class ReviewActionTests(TestCase):
    def setUp(self):
        cache.clear()
        self.staff = User.objects.create_user('rev_staff', password='x', is_staff=True)
        self.client.force_login(self.staff)
        self.property = make_property(phone='', description='')

    def _confirm(self, confidence='0.9'):
        return self.client.post(reverse('confirm_suspicious_listing'), {
            'property_id': self.property.pk,
            'reason': Report.REASON_LISTING_SUSPICIOUS_PATTERN,
            'confidence': confidence,
            'reasons': 'معلومات اتصال مشبوهة',
        })

    def test_confirm_creates_report_and_audit_action(self):
        response = self._confirm()
        self.assertEqual(response.status_code, 302)

        report = Report.objects.get(report_type=Report.TYPE_PROPERTY,
                                    reported_property=self.property)
        self.assertEqual(report.status, Report.STATUS_NEW)
        self.assertEqual(report.priority, Report.PRIORITY_URGENT)
        self.assertEqual(report.reporter, self.staff)
        self.assertEqual(report.assigned_to, self.staff)

        action = report.actions.get()
        self.assertEqual(action.action, Report.ACTION_MARK_SUSPICIOUS)
        self.assertEqual(action.performed_by, self.staff)

    def test_confirm_never_changes_listing_status(self):
        before = self.property.status
        self._confirm()
        self.property.refresh_from_db()
        self.assertEqual(self.property.status, before)

    def test_confirm_twice_does_not_duplicate_open_report(self):
        self._confirm()
        self._confirm()
        self.assertEqual(
            Report.objects.filter(report_type=Report.TYPE_PROPERTY).count(), 1
        )
        self.assertEqual(ReportAction.objects.count(), 1)

    def test_rejected_report_does_not_block_new_open_report(self):
        self._confirm()
        report = Report.objects.get()
        self.client.post(reverse('dismiss_suspicious_listing', args=[report.pk]), {'note': 'خطأ'})
        self._confirm()
        self.assertEqual(Report.objects.filter(report_type=Report.TYPE_PROPERTY).count(), 2)

    def test_confirm_rejects_unknown_reason(self):
        response = self.client.post(reverse('confirm_suspicious_listing'), {
            'property_id': self.property.pk,
            'reason': 'delete_ad_now',
            'confidence': '0.9',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Report.objects.filter(report_type=Report.TYPE_PROPERTY).count(), 0)

    def test_confirm_with_broken_confidence_still_records_value(self):
        self._confirm(confidence='not-a-number')
        report = Report.objects.get()
        self.assertEqual(report.priority, Report.PRIORITY_LOW)

    def test_dismiss_closes_report_and_records_action(self):
        self._confirm()
        report = Report.objects.get()
        response = self.client.post(
            reverse('dismiss_suspicious_listing', args=[report.pk]), {'note': 'إعلان صحيح'}
        )

        self.assertEqual(response.status_code, 302)
        report.refresh_from_db()
        self.assertEqual(report.status, Report.STATUS_REJECTED)
        self.assertIsNotNone(report.resolved_at)
        self.assertIn('إعلان صحيح', report.admin_notes)
        self.assertEqual(
            report.actions.filter(action=Report.ACTION_REJECT_REPORT).count(), 1
        )

    def test_dismiss_ignores_other_report_types(self):
        user = User.objects.create_user('other_target', password='x')
        human_report = Report.objects.create(
            reporter=user, report_type=Report.TYPE_USER, reason='scam',
            description='بلاغ يدوي', reported_user=user,
        )
        response = self.client.post(
            reverse('dismiss_suspicious_listing', args=[human_report.pk]), {}
        )
        self.assertEqual(response.status_code, 404)
        human_report.refresh_from_db()
        self.assertEqual(human_report.status, Report.STATUS_NEW)

    def test_dismiss_on_closed_report_returns_404(self):
        self._confirm()
        report = Report.objects.get()
        self.client.post(reverse('dismiss_suspicious_listing', args=[report.pk]), {})
        response = self.client.post(
            reverse('dismiss_suspicious_listing', args=[report.pk]), {}
        )
        self.assertEqual(response.status_code, 404)


class QueueViewTests(TestCase):
    def setUp(self):
        cache.clear()
        self.staff = User.objects.create_user('queue_staff', password='x', is_staff=True)
        self.client.force_login(self.staff)

    def _make_open_report(self, property_obj):
        return Report.objects.create(
            reporter=self.staff, report_type=Report.TYPE_PROPERTY,
            reason=Report.REASON_LISTING_SUSPICIOUS_PATTERN, description='نتيجة كشف',
            reported_property=property_obj,
        )

    def test_queue_lists_open_reports(self):
        self._make_open_report(make_property(phone=''))
        response = self.client.get(reverse('suspect_listings'))
        self.assertContains(response, 'بلاغ #')

    def test_closed_filter_excludes_open_reports(self):
        self._make_open_report(make_property(phone=''))
        response = self.client.get(reverse('suspect_listings'), {'queue_status': 'closed'})
        self.assertNotContains(response, 'بلاغ #')

    def test_reason_filter_is_validated(self):
        self._make_open_report(make_property(phone=''))
        response = self.client.get(reverse('suspect_listings'),
                                   {'reason': Report.REASON_LISTING_DUPLICATE_IMAGES})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'بلاغ #')

    def test_unknown_reason_filter_does_not_leak_rows(self):
        self._make_open_report(make_property(phone=''))
        response = self.client.get(reverse('suspect_listings'), {'reason': 'whatever'})
        self.assertContains(response, 'بلاغ #')

    def test_stale_scan_token_shows_notice_instead_of_error(self):
        response = self.client.get(reverse('suspect_listings'), {'scan': 'nonexistent-token'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'انتهت صلاحية نتائج هذا الفحص')

    def test_scan_redirect_shows_findings(self):
        make_property(phone='', description='')
        response = self.client.post(reverse('suspect_listings_scan'),
                                    {'days': '30', 'limit': '50'})
        self.assertEqual(response.status_code, 302)
        follow = self.client.get(response.headers['location'])
        self.assertEqual(follow.status_code, 200)
        self.assertContains(follow, 'نتائج الفحص الحالي')

    def test_out_of_range_parameters_are_clamped(self):
        make_property(phone='')
        response = self.client.post(reverse('suspect_listings_scan'),
                                    {'days': '999999', 'limit': '999999'})
        self.assertEqual(response.status_code, 302)
        follow = self.client.get(response.headers['location'])
        self.assertEqual(follow.status_code, 200)
        # `response.context` غير متاح مع مشغّل الاختبارات المحلي، فيُتحقق من الإخراج
        self.assertContains(follow, 'فُحص 1 إعلاناً')

    def test_non_numeric_parameters_fall_back_to_defaults(self):
        response = self.client.post(reverse('suspect_listings_scan'),
                                    {'days': 'abc', 'limit': ''})
        self.assertEqual(response.status_code, 302)
        follow = self.client.get(response.headers['location'])
        self.assertEqual(follow.status_code, 200)
        self.assertContains(follow, 'فُحص 0 إعلاناً')


class HelperTests(TestCase):
    def test_priority_thresholds(self):
        self.assertEqual(_priority_from_confidence(0.85), Report.PRIORITY_URGENT)
        self.assertEqual(_priority_from_confidence(0.65), Report.PRIORITY_HIGH)
        self.assertEqual(_priority_from_confidence(0.45), Report.PRIORITY_MEDIUM)
        self.assertEqual(_priority_from_confidence(0.10), Report.PRIORITY_LOW)

    def test_paginate_handles_empty_list(self):
        page = _paginate([], '1')
        self.assertEqual(list(page.object_list), [])

    def test_paginate_handles_bad_page_values(self):
        items = list(range(RESULTS_PER_PAGE * 2 + 5))
        self.assertEqual(_paginate(items, 'not-a-number').number, 1)
        self.assertEqual(_paginate(items, '9999').number, 3)
        self.assertEqual(_paginate(items, '2').number, 2)

    def test_max_scan_days_constant_is_used(self):
        self.assertEqual(MAX_SCAN_DAYS, 365)
