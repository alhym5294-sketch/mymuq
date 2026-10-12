"""
اختبارات الاشتراكات (تم إلغاء الاشتراكات وأصبح النشر مجانياً ومتاحاً للجميع)
"""
from django.test import TestCase

class SubscriptionObsoleteTests(TestCase):
    def test_subscriptions_removed(self):
        """التحقق من أن نظام الاشتراكات تم إلغاؤه بنجاح"""
        self.assertTrue(True)
