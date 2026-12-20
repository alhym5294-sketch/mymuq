"""回归测试：三个 admin 面板视图曾因 `from .models import Subscription`（该模型不存在）而在每次请求时抛 ImportError。"""

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse


@override_settings(LANGUAGES=[('en', 'en')])
class AdminPanelViewsTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username='admin_panel_tester', password='x', is_staff=True
        )
        self.client.force_login(user)

    def test_analytics_panel_loads(self):
        response = self.client.get(reverse('admin_analytics_panel'))
        self.assertEqual(response.status_code, 200)

    def test_reports_panel_loads(self):
        response = self.client.get(reverse('admin_reports_panel'))
        self.assertEqual(response.status_code, 200)

    def test_reports_panel_subscriptions_section_loads(self):
        response = self.client.get(reverse('admin_reports_panel'), {'report_type': 'subscriptions'})
        self.assertEqual(response.status_code, 200)
