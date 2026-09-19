"""
اختبارات نظام الاشتراكات (Subscription System).

يغطي:
  - AdvancedSubscriptionPlan
  - منطق عمل BrokerPlanSubscription (الصلاحية، الحصص، الاستبدال، التمديد، التجديد)
  - SubscriptionRenewalRequest
  - واجهات الموافقة/الرفض: approve_subscription_renewal / reject_subscription_renewal
"""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from .models import (
    AdvancedSubscriptionPlan,
    Broker,
    BrokerPlanSubscription,
    SubscriptionRenewalRequest,
)


def make_plan(**kwargs):
    """إنشاء خطة اشتراك متقدمة بقيم افتراضية قابلة للتجاوز."""
    defaults = dict(
        name='خطة اختبار',
        plan_type='properties_iraq',
        tier='regular',
        price_per_day=Decimal('1000'),
        max_properties=5,
        max_auctions=2,
        max_building_requests=0,
        allow_property_replacement=True,
        allow_subscription_renewal=True,
        allow_expired_renewal=True,
        extend_on_property_display=False,
        extend_days_per_display=0,
        is_active=True,
    )
    defaults.update(kwargs)
    return AdvancedSubscriptionPlan.objects.create(**defaults)


def make_broker(username='broker1', phone='07700000000', **kwargs):
    """إنشاء مستخدم + ملف دلال مرتبط به."""
    user = User.objects.create_user(
        username=username,
        email=f'{username}@example.com',
        password='testpass123',
    )
    return Broker.objects.create(user=user, phone=phone, **kwargs), user


def make_subscription(broker, plan, days=30, **kwargs):
    """إنشاء اشتراك نشط يبدأ الآن وينتهي بعد `days` يوم."""
    now = timezone.now()
    defaults = dict(
        broker=broker,
        plan=plan,
        start_date=now,
        end_date=now + timedelta(days=days),
        status='active',
    )
    defaults.update(kwargs)
    return BrokerPlanSubscription.objects.create(**defaults)


class AdvancedSubscriptionPlanTests(TestCase):
    def test_str_contains_name_and_tier(self):
        plan = make_plan(name='الخطة الذهبية', tier='premium')
        self.assertIn('الخطة الذهبية', str(plan))
        self.assertIn(plan.get_tier_display(), str(plan))

    def test_defaults(self):
        plan = make_plan()
        self.assertTrue(plan.is_active)
        self.assertTrue(plan.allow_property_replacement)
        self.assertEqual(plan.max_auctions, 2)


class BrokerPlanSubscriptionTimeTests(TestCase):
    def setUp(self):
        self.broker, _ = make_broker()
        self.plan = make_plan()

    def test_seconds_remaining_positive_when_active(self):
        sub = make_subscription(self.broker, self.plan, days=1)
        remaining = sub.get_seconds_remaining()
        self.assertGreater(remaining, 0)
        self.assertLessEqual(remaining, 24 * 3600)

    def test_seconds_remaining_zero_when_expired(self):
        sub = make_subscription(self.broker, self.plan, days=-1)
        self.assertEqual(sub.get_seconds_remaining(), 0)

    def test_actual_end_date_takes_priority(self):
        now = timezone.now()
        sub = make_subscription(self.broker, self.plan, days=1)
        sub.actual_end_date = now + timedelta(days=10)
        sub.save()
        remaining = sub.get_seconds_remaining()
        # يجب أن يعتمد على actual_end_date (≈10 أيام) وليس end_date (يوم واحد)
        self.assertGreater(remaining, 5 * 24 * 3600)

    def test_is_active_true(self):
        sub = make_subscription(self.broker, self.plan, days=5)
        self.assertTrue(sub.is_active())

    def test_is_active_false_when_expired(self):
        sub = make_subscription(self.broker, self.plan, days=-1)
        self.assertFalse(sub.is_active())

    def test_is_active_false_when_status_not_active(self):
        sub = make_subscription(self.broker, self.plan, days=5, status='suspended')
        self.assertFalse(sub.is_active())


class BrokerPlanSubscriptionQuotaTests(TestCase):
    def setUp(self):
        self.broker, _ = make_broker()
        self.plan = make_plan(max_properties=2, max_auctions=1)
        self.sub = make_subscription(self.broker, self.plan)

    def test_can_add_property_under_limit(self):
        self.sub.properties_used = 1
        self.assertTrue(self.sub.can_add_property())

    def test_cannot_add_property_at_limit(self):
        self.sub.properties_used = 2
        self.assertFalse(self.sub.can_add_property())

    def test_cannot_add_property_when_inactive(self):
        self.sub.status = 'expired'
        self.assertFalse(self.sub.can_add_property())

    def test_can_replace_property_requires_usage_and_flag(self):
        self.sub.properties_used = 1
        self.assertTrue(self.sub.can_replace_property())

        self.plan.allow_property_replacement = False
        self.plan.save()
        self.sub.refresh_from_db()
        self.assertFalse(self.sub.can_replace_property())

    def test_cannot_replace_property_when_none_used(self):
        self.sub.properties_used = 0
        self.assertFalse(self.sub.can_replace_property())

    def test_use_auction_increments_and_respects_limit(self):
        self.assertTrue(self.sub.can_add_auction())
        self.assertTrue(self.sub.use_auction())
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.auctions_used, 1)
        # وصلت للحد الأقصى (1)
        self.assertFalse(self.sub.can_add_auction())
        self.assertFalse(self.sub.use_auction())

    def test_replace_property_records_history(self):
        self.sub.properties_used = 1
        self.assertTrue(self.sub.replace_property(101, 202))
        self.sub.refresh_from_db()
        self.assertEqual(self.sub.properties_replaced, 1)
        self.assertIsNotNone(self.sub.last_replaced_at)
        self.assertEqual(len(self.sub.replacement_history), 1)
        entry = self.sub.replacement_history[0]
        self.assertEqual(entry['old_property_id'], 101)
        self.assertEqual(entry['new_property_id'], 202)

    def test_replace_property_fails_when_not_allowed(self):
        self.sub.properties_used = 0
        self.assertFalse(self.sub.replace_property(1, 2))


class BrokerPlanSubscriptionExtendAndRenewTests(TestCase):
    def setUp(self):
        self.broker, _ = make_broker()

    def test_extend_on_display_noop_when_disabled(self):
        plan = make_plan(extend_on_property_display=False, extend_days_per_display=5)
        sub = make_subscription(self.broker, plan, days=10)
        original_end = sub.end_date
        self.assertFalse(sub.extend_on_display())
        sub.refresh_from_db()
        self.assertEqual(sub.end_date, original_end)

    def test_extend_on_display_extends_end_date(self):
        plan = make_plan(extend_on_property_display=True, extend_days_per_display=3)
        sub = make_subscription(self.broker, plan, days=10)
        original_end = sub.end_date
        self.assertTrue(sub.extend_on_display())
        sub.refresh_from_db()
        self.assertEqual(sub.end_date, original_end + timedelta(days=3))

    def test_extend_on_display_extends_actual_end_date_when_set(self):
        plan = make_plan(extend_on_property_display=True, extend_days_per_display=2)
        sub = make_subscription(self.broker, plan, days=10)
        sub.actual_end_date = timezone.now() + timedelta(days=20)
        sub.save()
        actual_before = sub.actual_end_date
        sub.extend_on_display()
        sub.refresh_from_db()
        self.assertEqual(sub.actual_end_date, actual_before + timedelta(days=2))

    def test_renew_active_extends_from_end_date(self):
        plan = make_plan()
        sub = make_subscription(self.broker, plan, days=10)
        original_end = sub.end_date
        sub.renew(5)
        sub.refresh_from_db()
        self.assertEqual(sub.end_date, original_end + timedelta(days=5))
        self.assertEqual(sub.status, 'active')

    def test_renew_expired_extends_from_now(self):
        plan = make_plan()
        sub = make_subscription(self.broker, plan, days=-10, status='expired')
        before = timezone.now()
        sub.renew(7)
        sub.refresh_from_db()
        expected_min = before + timedelta(days=7)
        self.assertGreaterEqual(sub.end_date, expected_min - timedelta(minutes=1))
        self.assertEqual(sub.status, 'active')
        self.assertTrue(sub.is_active())


class SubscriptionRenewalRequestModelTests(TestCase):
    def setUp(self):
        self.broker, _ = make_broker()
        self.plan = make_plan(name='خطة التجديد')

    def test_default_status_pending(self):
        req = SubscriptionRenewalRequest.objects.create(
            broker=self.broker,
            plan=self.plan,
            days_requested=30,
            estimated_cost=Decimal('30000'),
        )
        self.assertEqual(req.status, 'pending')
        self.assertEqual(req.priority, SubscriptionRenewalRequest.PRIORITY_NORMAL)

    def test_str_uses_plan_name(self):
        req = SubscriptionRenewalRequest.objects.create(
            broker=self.broker,
            plan=self.plan,
            days_requested=30,
            estimated_cost=Decimal('30000'),
        )
        self.assertIn('خطة التجديد', str(req))


class SubscriptionRenewalApprovalViewTests(TestCase):
    """اختبارات واجهة approve_subscription_renewal."""

    def setUp(self):
        self.client = Client()
        self.broker, _ = make_broker(username='target_broker')
        self.plan = make_plan(name='خطة الموافقة')

        self.admin = User.objects.create_superuser(
            username='admin', email='admin@example.com', password='adminpass123'
        )
        self.regular_user = User.objects.create_user(
            username='regular', email='regular@example.com', password='regularpass123'
        )

        self.renewal = SubscriptionRenewalRequest.objects.create(
            broker=self.broker,
            plan=self.plan,
            days_requested=30,
            estimated_cost=Decimal('50000'),
            regular_count=5,
            premium_count=2,
            status='pending',
        )
        self.url = reverse('approve_subscription_renewal', args=[self.renewal.id])

    def _login_admin(self):
        self.client.force_login(self.admin)

    def test_login_required(self):
        resp = self.client.post(self.url)
        self.assertIn(resp.status_code, (302, 401, 403))
        self.renewal.refresh_from_db()
        self.assertEqual(self.renewal.status, 'pending')

    def test_get_method_not_allowed(self):
        self._login_admin()
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 405)

    def test_non_admin_cannot_approve(self):
        self.client.force_login(self.regular_user)
        resp = self.client.post(self.url)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertFalse(data['success'])
        self.renewal.refresh_from_db()
        self.assertEqual(self.renewal.status, 'pending')

    def test_approve_creates_subscription_and_activates_broker(self):
        self._login_admin()
        resp = self.client.post(self.url)
        data = resp.json()
        self.assertTrue(data['success'], msg=data)

        self.renewal.refresh_from_db()
        self.assertEqual(self.renewal.status, 'approved')
        self.assertEqual(self.renewal.approved_by, self.admin)
        self.assertIsNotNone(self.renewal.approved_at)

        sub = BrokerPlanSubscription.objects.get(broker=self.broker)
        self.assertEqual(sub.status, 'active')
        self.assertEqual(sub.plan, self.plan)
        self.assertTrue(sub.is_active())

        self.broker.refresh_from_db()
        self.assertEqual(self.broker.remaining_regular_posts, 5)
        self.assertEqual(self.broker.remaining_premium_posts, 2)
        self.assertFalse(self.broker.is_suspended)
        self.assertTrue(self.broker.can_add_properties)

    def test_cannot_approve_twice(self):
        self._login_admin()
        self.client.post(self.url)
        resp = self.client.post(self.url)
        data = resp.json()
        self.assertFalse(data['success'])
        # لا يجب إنشاء اشتراك مكرر
        self.assertEqual(BrokerPlanSubscription.objects.filter(broker=self.broker).count(), 1)

    def test_cannot_approve_expired_request(self):
        # طلب أُنشئ قبل أكثر من 30 يوماً
        SubscriptionRenewalRequest.objects.filter(pk=self.renewal.pk).update(
            created_at=timezone.now() - timedelta(days=31)
        )
        self._login_admin()
        resp = self.client.post(self.url)
        data = resp.json()
        self.assertFalse(data['success'])
        self.renewal.refresh_from_db()
        self.assertEqual(self.renewal.status, 'pending')

    def test_cannot_approve_cost_over_limit(self):
        SubscriptionRenewalRequest.objects.filter(pk=self.renewal.pk).update(
            estimated_cost=Decimal('10000001')
        )
        self._login_admin()
        resp = self.client.post(self.url)
        data = resp.json()
        self.assertFalse(data['success'])
        self.renewal.refresh_from_db()
        self.assertEqual(self.renewal.status, 'pending')

    def test_approve_existing_subscription_renews_it(self):
        existing = make_subscription(self.broker, self.plan, days=5)
        existing.total_paid = Decimal('1000')
        existing.save()
        self.renewal.current_subscription = existing
        self.renewal.estimated_cost = Decimal('2500')
        self.renewal.save()

        self._login_admin()
        resp = self.client.post(self.url)
        self.assertTrue(resp.json()['success'])

        existing.refresh_from_db()
        # تم تمديد الاشتراك القائم بدلاً من إنشاء جديد
        self.assertEqual(BrokerPlanSubscription.objects.filter(broker=self.broker).count(), 1)
        self.assertEqual(existing.total_paid, Decimal('3500'))
        self.assertTrue(existing.is_active())


class SubscriptionRenewalRejectionViewTests(TestCase):
    """اختبارات واجهة reject_subscription_renewal."""

    def setUp(self):
        import json
        self._json = json
        self.client = Client()
        self.broker, _ = make_broker(username='reject_broker')
        self.plan = make_plan(name='خطة الرفض')
        self.admin = User.objects.create_superuser(
            username='admin2', email='admin2@example.com', password='adminpass123'
        )
        self.regular_user = User.objects.create_user(
            username='regular2', email='regular2@example.com', password='regularpass123'
        )
        self.renewal = SubscriptionRenewalRequest.objects.create(
            broker=self.broker,
            plan=self.plan,
            days_requested=30,
            estimated_cost=Decimal('50000'),
            status='pending',
        )
        self.url = reverse('reject_subscription_renewal', args=[self.renewal.id])

    def _post(self, reason='غير مستوفٍ للشروط'):
        return self.client.post(
            self.url,
            data=self._json.dumps({'reason': reason}),
            content_type='application/json',
        )

    def test_non_admin_cannot_reject(self):
        self.client.force_login(self.regular_user)
        resp = self._post()
        self.assertFalse(resp.json()['success'])
        self.renewal.refresh_from_db()
        self.assertEqual(self.renewal.status, 'pending')

    def test_admin_rejects_request(self):
        self.client.force_login(self.admin)
        resp = self._post('سبب الرفض')
        self.assertTrue(resp.json()['success'])
        self.renewal.refresh_from_db()
        self.assertEqual(self.renewal.status, 'rejected')
        self.assertEqual(self.renewal.rejection_reason, 'سبب الرفض')
        self.assertEqual(self.renewal.rejected_by, self.admin)
        self.assertIsNotNone(self.renewal.rejected_at)

    def test_cannot_reject_twice(self):
        self.client.force_login(self.admin)
        self._post()
        resp = self._post()
        self.assertFalse(resp.json()['success'])

    def test_rejects_overly_long_reason(self):
        self.client.force_login(self.admin)
        resp = self._post('ط' * 501)
        self.assertFalse(resp.json()['success'])
        self.renewal.refresh_from_db()
        self.assertEqual(self.renewal.status, 'pending')

    def test_strips_html_from_reason(self):
        self.client.force_login(self.admin)
        resp = self._post('<script>alert(1)</script>سبب')
        self.assertTrue(resp.json()['success'])
        self.renewal.refresh_from_db()
        self.assertNotIn('<script>', self.renewal.rejection_reason)
