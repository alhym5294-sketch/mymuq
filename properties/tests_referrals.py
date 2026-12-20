"""Tests for referrals: code issuance, claim flow, abuse gates, listing, commission."""
import json
import uuid

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase

from .advanced_search_engine import FilterBuilder, SmartSearchEngine
from .models import Referral, ReferralCode
from .referrals import CLAIM_LIMIT_PER_HOUR

ME_URL = '/api/referrals/me/'
CLAIM_URL = '/api/referrals/claim/'
LIST_URL = '/api/referrals/list/'


def _unique():
    return uuid.uuid4().hex[:8]


class ReferralTestCase(TestCase):
    def setUp(self):
        cache.clear()
        self.user_a = User.objects.create_user(username=f'ra_{_unique()}', password='x')
        self.user_b = User.objects.create_user(username=f'rb_{_unique()}', password='x')
        self.user_c = User.objects.create_user(username=f'rc_{_unique()}', password='x')
        self.staff = User.objects.create_user(username=f'rs_{_unique()}',
                                              password='x', is_staff=True)

    def _post(self, url, data, user=None):
        if user is not None:
            self.client.force_login(user)
        return self.client.post(url, json.dumps(data), content_type='application/json')

    def _get(self, url, user=None):
        if user is not None:
            self.client.force_login(user)
        return self.client.get(url)


class ReferralCodeTests(ReferralTestCase):
    def test_anonymous_denied(self):
        resp = self._get(ME_URL)
        self.assertIn(resp.status_code, (401, 403))

    def test_code_created_and_stable(self):
        first = self._get(ME_URL, self.user_a)
        self.assertEqual(first.status_code, 200)
        body = json.loads(first.content)
        self.assertTrue(body['success'])
        self.assertEqual(len(body['code']), 8)
        self.assertEqual(body['stats']['total'], 0)

        second = self._get(ME_URL, self.user_a)
        self.assertEqual(json.loads(second.content)['code'], body['code'])
        self.assertEqual(ReferralCode.objects.filter(user=self.user_a).count(), 1)

    def test_codes_unique_per_user(self):
        self._get(ME_URL, self.user_a)
        resp = self._get(ME_URL, self.user_b)
        code_b = json.loads(resp.content)['code']
        self.assertNotEqual(code_b, ReferralCode.objects.get(user=self.user_a).code)


class ReferralClaimTests(ReferralTestCase):
    def setUp(self):
        super().setUp()
        self.code_a = ReferralCode.get_or_create_for_user(self.user_a).code

    def test_claim_requires_login(self):
        resp = self._post(CLAIM_URL, {'code': self.code_a})
        self.assertIn(resp.status_code, (401, 403))

    def test_claim_success(self):
        resp = self._post(CLAIM_URL, {'code': self.code_a}, user=self.user_b)
        self.assertEqual(resp.status_code, 201)
        body = json.loads(resp.content)
        self.assertTrue(body['success'])
        referral = Referral.objects.get(referred_user=self.user_b)
        self.assertEqual(referral.referrer, self.user_a)
        self.assertEqual(referral.status, Referral.STATUS_SIGNED_UP)
        self.assertEqual(referral.code_snapshot, self.code_a)

    def test_claim_normalizes_case_and_spaces(self):
        resp = self._post(CLAIM_URL, {'code': f'  {self.code_a.lower()} '}, user=self.user_b)
        self.assertEqual(resp.status_code, 201)

    def test_self_claim_blocked(self):
        resp = self._post(CLAIM_URL, {'code': self.code_a}, user=self.user_a)
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(json.loads(resp.content)['error_code'], 'self_referral')
        self.assertFalse(Referral.objects.exists())

    def test_invalid_code_404(self):
        resp = self._post(CLAIM_URL, {'code': 'ZZZZZZZZ'}, user=self.user_b)
        self.assertEqual(resp.status_code, 404)
        self.assertEqual(json.loads(resp.content)['error_code'], 'invalid_code')

    def test_missing_code_field(self):
        resp = self._post(CLAIM_URL, {}, user=self.user_b)
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(json.loads(resp.content)['error_code'], 'code_required')

    def test_inactive_code_rejected(self):
        ReferralCode.objects.filter(user=self.user_a).update(is_active=False)
        resp = self._post(CLAIM_URL, {'code': self.code_a}, user=self.user_b)
        self.assertEqual(resp.status_code, 404)

    def test_double_claim_conflict(self):
        self._post(CLAIM_URL, {'code': self.code_a}, user=self.user_b)
        code_c = ReferralCode.get_or_create_for_user(self.user_c).code
        resp = self._post(CLAIM_URL, {'code': code_c}, user=self.user_b)
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(json.loads(resp.content)['error_code'], 'already_referred')
        self.assertEqual(Referral.objects.filter(referred_user=self.user_b).count(), 1)

    def test_rate_limit_blocks_after_threshold(self):
        for i in range(CLAIM_LIMIT_PER_HOUR):
            resp = self._post(CLAIM_URL, {'code': f'BAD{i}ZZZZZ'}, user=self.user_b)
            self.assertEqual(resp.status_code, 404)
        resp = self._post(CLAIM_URL, {'code': self.code_a}, user=self.user_b)
        self.assertEqual(resp.status_code, 429)
        self.assertEqual(json.loads(resp.content)['error_code'], 'too_many_attempts')
        self.assertFalse(Referral.objects.exists())

    def test_successful_claim_resets_attempt_counter(self):
        self._post(CLAIM_URL, {'code': 'BADCODE_X'}, user=self.user_b)
        resp = self._post(CLAIM_URL, {'code': self.code_a}, user=self.user_b)
        self.assertEqual(resp.status_code, 201)
        # After a success the counter is cleared, so another stranger's
        # failed guesses are counted in a fresh window (not spillover from b)
        stranger = User.objects.create_user(username=f'rz_{_unique()}', password='x')
        resp = self._post(CLAIM_URL, {'code': self.code_a}, user=stranger)
        self.assertEqual(resp.status_code, 201)


class ReferralListTests(ReferralTestCase):
    def test_list_scoped_to_referrer(self):
        code_a = ReferralCode.get_or_create_for_user(self.user_a).code
        self._post(CLAIM_URL, {'code': code_a}, user=self.user_b)

        body = json.loads(self._get(LIST_URL, self.user_a).content)
        self.assertEqual(len(body['results']), 1)
        self.assertEqual(body['results'][0]['referred_username'], self.user_b.username)
        self.assertEqual(body['stats']['total'], 1)
        self.assertEqual(body['stats']['signed_up'], 1)

        other = json.loads(self._get(LIST_URL, self.user_c).content)
        self.assertEqual(other['results'], [])
        self.assertEqual(other['stats']['total'], 0)

    def test_list_requires_login(self):
        self.assertIn(self._get(LIST_URL).status_code, (401, 403))

    def test_limit_param(self):
        code_a = ReferralCode.get_or_create_for_user(self.user_a).code
        for _ in range(3):
            stranger = User.objects.create_user(username=f'rx_{_unique()}', password='x')
            self._post(CLAIM_URL, {'code': code_a}, user=stranger)
        resp = self._get(LIST_URL + '?limit=2', self.user_a)
        body = json.loads(resp.content)
        self.assertEqual(len(body['results']), 2)
        # Stats are global, not limited by page size
        self.assertEqual(body['stats']['total'], 3)


class ReferralCommissionTests(ReferralTestCase):
    def setUp(self):
        super().setUp()
        code_a = ReferralCode.get_or_create_for_user(self.user_a).code
        self._post(CLAIM_URL, {'code': code_a}, user=self.user_b)
        self.referral = Referral.objects.get(referred_user=self.user_b)
        self.url = f'/api/referrals/{self.referral.id}/commission/'

    def test_non_staff_forbidden(self):
        resp = self._post(self.url, {'commission': '50000'}, user=self.user_a)
        self.assertIn(resp.status_code, (401, 403))

    def test_commission_marks_converted(self):
        resp = self._post(self.url, {'commission': '150000.50'}, user=self.staff)
        self.assertEqual(resp.status_code, 200)
        self.referral.refresh_from_db()
        self.assertEqual(self.referral.status, Referral.STATUS_CONVERTED)
        self.assertEqual(str(self.referral.commission), '150000.50')
        self.assertIsNotNone(self.referral.converted_at)

        stats = json.loads(self._get(LIST_URL, self.user_a).content)['stats']
        self.assertEqual(stats['converted'], 1)
        self.assertEqual(stats['commission_total'], '150000.50')

    def test_negative_commission_rejected(self):
        resp = self._post(self.url, {'commission': '-5'}, user=self.staff)
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(json.loads(resp.content)['error_code'], 'invalid_commission')

    def test_non_numeric_commission_rejected(self):
        resp = self._post(self.url, {'commission': 'abc'}, user=self.staff)
        self.assertEqual(resp.status_code, 400)

    def test_unknown_referral_404(self):
        resp = self._post('/api/referrals/999999/commission/',
                          {'commission': '10'}, user=self.staff)
        self.assertEqual(resp.status_code, 404)


PAGE_URL = '/dashboard/referrals/'


class ReferralUITests(ReferralTestCase):
    def setUp(self):
        super().setUp()
        self.code_a = ReferralCode.get_or_create_for_user(self.user_a).code

    def test_landing_anonymous_stores_code_and_goes_to_register(self):
        resp = self.client.get(f'/r/{self.code_a}/')
        self.assertRedirects(resp, '/register/', fetch_redirect_response=False)
        self.assertEqual(self.client.session.get('referral_code'), self.code_a)

    def test_landing_invalid_code_does_not_store(self):
        resp = self.client.get('/r/NOPE1234/')
        self.assertEqual(resp.status_code, 302)
        self.assertNotIn('referral_code', self.client.session)

    def test_landing_authenticated_claims(self):
        resp = self._get(f'/r/{self.code_a}/', self.user_b)
        self.assertRedirects(resp, PAGE_URL, fetch_redirect_response=False)
        self.assertTrue(Referral.objects.filter(
            referrer=self.user_a, referred_user=self.user_b).exists())

    def test_landing_normalizes_case(self):
        self.client.get(f'/r/{self.code_a.lower()}/')
        self.assertEqual(self.client.session.get('referral_code'), self.code_a)

    def test_page_requires_login(self):
        resp = self.client.get(PAGE_URL)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('login', resp['Location'])

    def test_page_shows_code_and_stats(self):
        self._post(CLAIM_URL, {'code': self.code_a}, user=self.user_b)
        resp = self._get(PAGE_URL, self.user_a)
        self.assertEqual(resp.status_code, 200)
        content = resp.content.decode()
        self.assertIn(self.code_a, content)
        self.assertIn(self.user_b.username, content)

    def test_signup_attach_success_and_silence(self):
        from .referrals import attach_referral_on_signup
        referral = attach_referral_on_signup(self.user_c, self.code_a)
        self.assertIsNotNone(referral)
        # already referred -> silent None, no exception
        self.assertIsNone(attach_referral_on_signup(self.user_c, self.code_a))
        # empty code -> silent None
        self.assertIsNone(attach_referral_on_signup(self.user_b, ''))


class SearchTransactionTypeFilterTests(TestCase):
    """transaction_type هو facet معروف بـ purpose — يجب ألا ينفجر البحث."""

    def test_transaction_type_filter_maps_to_purpose(self):
        from decimal import Decimal

        from .models import Property
        tag = _unique()
        Property.objects.create(
            title=f'عقار للبيع {tag}', type='apartment', governorate='baghdad',
            city='بغداد', district='الكرادة', location='بغداد',
            price=Decimal('50000000'), area=Decimal('100'),
            status='published', purpose='sale',
        )
        Property.objects.create(
            title=f'عقار للإيجار {tag}', type='apartment', governorate='baghdad',
            city='بغداد', district='الكرادة', location='بغداد',
            price=Decimal('500000'), area=Decimal('80'),
            status='published', purpose='rent',
        )
        engine = SmartSearchEngine(query_text='', filters={'transaction_type': 'sale'},
                                   user=None)
        results = engine.search()
        self.assertEqual(results.count(), 1)

    def test_available_filters_expose_purpose_facet(self):
        filters = FilterBuilder.get_available_filters()
        self.assertIn('transaction_types', filters)


class NotificationInboxApiTests(TestCase):
    """v1 inbox is read-only: writes via the collection route must not create rows."""

    def setUp(self):
        self.user = User.objects.create_user(username=f'n_{_unique()}', password='x')

    def test_post_to_collection_is_method_not_allowed(self):
        self.client.force_login(self.user)
        resp = self.client.post('/api/v1/notifications/',
                                json.dumps({'title': 'x'}),
                                content_type='application/json')
        self.assertEqual(resp.status_code, 405)

    def test_list_is_scoped_and_empty_ok(self):
        self.client.force_login(self.user)
        resp = self.client.get('/api/v1/notifications/')
        self.assertEqual(resp.status_code, 200)
        body = json.loads(resp.content)
        self.assertTrue(body['success'])
        self.assertEqual(body['data'], [])
