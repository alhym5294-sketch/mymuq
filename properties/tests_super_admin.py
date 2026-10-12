"""
Super Admin System Tests
Comprehensive tests for the Super Admin Control Center.
"""

from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.utils import timezone
from django.urls import reverse
from django.core.exceptions import PermissionDenied

from .models import (
    SuperAdminSession, DashboardStats, SuperAdminAuditLog,
    Role, UserRole, Broker, Office, BrokerChannel
)
from .super_admin_helpers import (
    is_super_admin, is_platform_admin, get_user_role,
    has_dashboard_permission, log_super_admin_action,
    can_impersonate_user, get_active_super_admin_session
)


class SuperAdminPermissionTests(TestCase):
    """Test Super Admin permission system"""
    
    def setUp(self):
        """Set up test users and roles"""
        # Create users
        self.super_admin_user = User.objects.create_user(
            username='superadmin', email='superadmin@test.com', password='testpass123'
        )
        self.platform_admin_user = User.objects.create_user(
            username='platformadmin', email='platformadmin@test.com', password='testpass123'
        )
        self.regular_user = User.objects.create_user(
            username='regularuser', email='regularuser@test.com', password='testpass123'
        )
        self.broker_user = User.objects.create_user(
            username='broker', email='broker@test.com', password='testpass123'
        )
        
        # Create roles
        self.super_admin_role = Role.objects.create(
            name='super_admin',
            display_name='Super Admin',
            is_active=True,
            can_access_admin_panel=True,
            can_manage_users=True,
            can_manage_brokers=True
        )
        
        self.admin_role = Role.objects.create(
            name='admin',
            display_name='Platform Admin',
            is_active=True,
            can_access_admin_panel=True
        )
        
        self.broker_role = Role.objects.create(
            name='main_broker',
            display_name='Main Broker',
            is_active=True
        )
        
        # Assign roles
        UserRole.objects.create(
            user=self.super_admin_user,
            role=self.super_admin_role
        )
        
        UserRole.objects.create(
            user=self.platform_admin_user,
            role=self.admin_role
        )
        
        UserRole.objects.create(
            user=self.broker_user,
            role=self.broker_role
        )
    
    def test_is_super_admin(self):
        """Test Super Admin detection"""
        self.assertTrue(is_super_admin(self.super_admin_user))
        self.assertFalse(is_super_admin(self.platform_admin_user))
        self.assertFalse(is_super_admin(self.regular_user))
        self.assertFalse(is_super_admin(self.broker_user))
    
    def test_is_platform_admin(self):
        """Test Platform Admin detection"""
        self.assertTrue(is_platform_admin(self.platform_admin_user))
        self.assertFalse(is_platform_admin(self.super_admin_user))
        self.assertFalse(is_platform_admin(self.regular_user))
    
    def test_get_user_role(self):
        """Test user role retrieval"""
        super_admin_role = get_user_role(self.super_admin_user)
        self.assertEqual(super_admin_role.name, 'super_admin')
        
        platform_admin_role = get_user_role(self.platform_admin_user)
        self.assertEqual(platform_admin_role.name, 'admin')
        
        broker_role = get_user_role(self.broker_user)
        self.assertEqual(broker_role.name, 'main_broker')
        
        regular_role = get_user_role(self.regular_user)
        self.assertIsNone(regular_role)
    
    def test_can_impersonate_user(self):
        """Test user impersonation permissions"""
        # Super admin can impersonate regular user
        self.assertTrue(can_impersonate_user(self.super_admin_user, self.regular_user))
        
        # Super admin cannot impersonate another super admin
        self.assertFalse(can_impersonate_user(self.super_admin_user, self.super_admin_user))
        
        # Regular user cannot impersonate anyone
        self.assertFalse(can_impersonate_user(self.regular_user, self.broker_user))
        
        # Platform admin cannot impersonate super admin
        self.assertFalse(can_impersonate_user(self.platform_admin_user, self.super_admin_user))


class SuperAdminDashboardTests(TestCase):
    """Test Super Admin Dashboard access and functionality"""
    
    def setUp(self):
        """Set up test data"""
        # Create Super Admin
        self.super_admin = User.objects.create_superuser(
            username='superadmin', email='superadmin@test.com', password='testpass123'
        )
        
        # Create regular user
        self.regular_user = User.objects.create_user(
            username='regularuser', email='regularuser@test.com', password='testpass123'
        )
        
        # Create test dashboard data
        self.broker = Broker.objects.create(
            user=self.regular_user,
            office_name='Test Broker',
            phone='1234567890',
            role=Broker.ROLE_MAIN
        )
        
        self.office = Office.objects.create(
            name='Test Office',
            owner=self.regular_user,
            phone='0987654321'
        )
        
        self.channel = BrokerChannel.objects.create(
            broker=self.broker,
            name='Test Channel',
            status=BrokerChannel.STATUS_ACTIVE
        )
        
        # Create dashboard stats
        DashboardStats.get_or_create_stats('broker', self.broker.id, self.regular_user)
        DashboardStats.get_or_create_stats('office', self.office.id, self.regular_user)
        DashboardStats.get_or_create_stats('channel', self.channel.id, self.regular_user)
    
    def test_super_admin_overview_access(self):
        """Test Super Admin can access overview page"""
        client = Client()
        client.login(username='superadmin', password='testpass123')
        
        response = client.get(reverse('super_admin_overview'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'SUPER ADMIN CONTROL CENTER')
    
    def test_regular_user_cannot_access_super_admin(self):
        """Test regular user cannot access Super Admin pages"""
        client = Client()
        client.login(username='regularuser', password='testpass123')
        
        response = client.get(reverse('super_admin_overview'))
        self.assertEqual(response.status_code, 403)  # PermissionDenied
    
    def test_super_admin_dashboards_page(self):
        """Test Super Admin can view all dashboards"""
        client = Client()
        client.login(username='superadmin', password='testpass123')
        
        response = client.get(reverse('super_admin_dashboards'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'جميع اللوحات')
    
    def test_dashboard_detail_page(self):
        """Test Super Admin can view dashboard details"""
        client = Client()
        client.login(username='superadmin', password='testpass123')
        
        response = client.get(reverse('super_admin_dashboard_detail', args=['broker', self.broker.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Broker')
    
    def test_start_view_only_mode(self):
        """Test starting view-only mode"""
        client = Client()
        client.login(username='superadmin', password='testpass123')
        
        response = client.post(
            reverse('start_view_only_mode', args=['broker', self.broker.id]),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('session_id', data)
    
    def test_end_view_only_mode(self):
        """Test ending view-only mode"""
        client = Client()
        client.login(username='superadmin', password='testpass123')
        
        # First start a session
        start_response = client.post(
            reverse('start_view_only_mode', args=['broker', self.broker.id]),
            content_type='application/json'
        )
        session_id = start_response.json()['session_id']
        
        # Set session in the client
        session = client.session
        session['super_admin_view_only'] = True
        session['super_admin_session_id'] = session_id
        session.save()
        
        # End the session
        response = client.post(
            reverse('end_view_only_mode'),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])


class SuperAdminModelsTests(TestCase):
    """Test Super Admin models"""
    
    def setUp(self):
        """Set up test data"""
        self.super_admin = User.objects.create_superuser(
            username='superadmin', email='superadmin@test.com', password='testpass123'
        )
        
        self.target_user = User.objects.create_user(
            username='targetuser', email='target@test.com', password='testpass123'
        )
        
        self.broker = Broker.objects.create(
            user=self.target_user,
            office_name='Test Broker',
            phone='1234567890',
            role=Broker.ROLE_MAIN
        )
    
    def test_super_admin_session_creation(self):
        """Test Super Admin session creation"""
        session = SuperAdminSession.objects.create(
            super_admin=self.super_admin,
            dashboard_type='broker',
            dashboard_id=self.broker.id,
            session_type=SuperAdminSession.SESSION_TYPE_VIEW_ONLY,
            ip_address='127.0.0.1',
            user_agent='Test Agent'
        )
        
        self.assertEqual(session.super_admin, self.super_admin)
        self.assertEqual(session.dashboard_type, 'broker')
        self.assertEqual(session.dashboard_id, self.broker.id)
        self.assertTrue(session.is_active)
    
    def test_super_admin_session_ending(self):
        """Test Super Admin session ending"""
        session = SuperAdminSession.objects.create(
            super_admin=self.super_admin,
            dashboard_type='broker',
            dashboard_id=self.broker.id,
            session_type=SuperAdminSession.SESSION_TYPE_VIEW_ONLY,
            ip_address='127.0.0.1',
            user_agent='Test Agent'
        )
        
        session.end_session('Test termination')
        
        self.assertFalse(session.is_active)
        self.assertIsNotNone(session.ended_at)
        self.assertEqual(session.termination_reason, 'Test termination')
    
    def test_dashboard_stats_creation(self):
        """Test Dashboard stats creation"""
        stats = DashboardStats.get_or_create_stats('broker', self.broker.id, self.target_user)
        
        self.assertEqual(stats.dashboard_type, 'broker')
        self.assertEqual(stats.dashboard_id, self.broker.id)
        self.assertEqual(stats.owner, self.target_user)
        self.assertEqual(stats.health_score, 100)
    
    def test_health_score_calculation(self):
        """Test health score calculation"""
        stats = DashboardStats.get_or_create_stats('broker', self.broker.id, self.target_user)
        
        # Add some errors
        stats.error_count = 10
        stats.save()
        
        # Calculate health score
        health_score = stats.calculate_health_score()
        
        # Should be lower than 100 due to errors
        self.assertLess(health_score, 100)
        self.assertGreaterEqual(health_score, 0)
    
    def test_audit_log_creation(self):
        """Test audit log creation"""
        log = SuperAdminAuditLog.log_action(
            super_admin=self.super_admin,
            action='view',
            target_type='broker',
            target_id=self.broker.id,
            target_name='Test Broker',
            dashboard_type='broker',
            dashboard_id=self.broker.id,
            description='Test action',
            success=True,
            ip_address='127.0.0.1',
            user_agent='Test Agent'
        )
        
        self.assertEqual(log.super_admin, self.super_admin)
        self.assertEqual(log.action, 'view')
        self.assertEqual(log.target_type, 'broker')
        self.assertTrue(log.success)


class SuperAdminDataIsolationTests(TestCase):
    """Test data isolation between dashboards"""
    
    def setUp(self):
        """Set up test data with multiple dashboards"""
        # Create users
        self.super_admin = User.objects.create_superuser(
            username='superadmin', email='superadmin@test.com', password='testpass123'
        )
        
        self.user1 = User.objects.create_user(
            username='user1', email='user1@test.com', password='testpass123'
        )
        
        self.user2 = User.objects.create_user(
            username='user2', email='user2@test.com', password='testpass123'
        )
        
        # Create brokers for different users
        self.broker1 = Broker.objects.create(
            user=self.user1,
            office_name='Broker 1',
            phone='1111111111',
            role=Broker.ROLE_MAIN
        )
        
        self.broker2 = Broker.objects.create(
            user=self.user2,
            office_name='Broker 2',
            phone='2222222222',
            role=Broker.ROLE_MAIN
        )
        
        # Create properties for each broker
        from .models import Property
        self.property1 = Property.objects.create(
            broker=self.broker1,
            title='Property 1',
            type='apartment',
            price=100000,
            district='Baghdad',
            status='active'
        )
        
        self.property2 = Property.objects.create(
            broker=self.broker2,
            title='Property 2',
            type='house',
            price=200000,
            district='Basra',
            status='active'
        )
    
    def test_broker_can_only_own_properties(self):
        """Test that broker can only access their own properties"""
        # This would be tested in the actual views
        # For now, we test the model relationships
        self.assertEqual(self.property1.broker, self.broker1)
        self.assertEqual(self.property2.broker, self.broker2)
        
        # Ensure no cross-ownership
        self.assertNotEqual(self.property1.broker, self.broker2)
        self.assertNotEqual(self.property2.broker, self.broker1)
    
    def test_dashboard_stats_isolation(self):
        """Test that dashboard stats are isolated"""
        stats1 = DashboardStats.get_or_create_stats('broker', self.broker1.id, self.user1)
        stats2 = DashboardStats.get_or_create_stats('broker', self.broker2.id, self.user2)
        
        self.assertEqual(stats1.owner, self.user1)
        self.assertEqual(stats2.owner, self.user2)
        
        # Ensure no cross-contamination
        self.assertNotEqual(stats1.owner, stats2.owner)


class SuperAdminAPITests(TestCase):
    """Test Super Admin API endpoints"""
    
    def setUp(self):
        """Set up test data"""
        self.super_admin = User.objects.create_superuser(
            username='superadmin', email='superadmin@test.com', password='testpass123'
        )
        
        self.regular_user = User.objects.create_user(
            username='regularuser', email='regularuser@test.com', password='testpass123'
        )
        
        self.broker = Broker.objects.create(
            user=self.regular_user,
            office_name='Test Broker',
            phone='1234567890',
            role=Broker.ROLE_MAIN
        )
        
        DashboardStats.get_or_create_stats('broker', self.broker.id, self.regular_user)
    
    def test_api_dashboard_stats_requires_super_admin(self):
        """Test that API endpoint requires Super Admin"""
        client = Client()
        
        # Test without authentication
        response = client.get(reverse('super_admin_api_dashboard_stats'))
        self.assertEqual(response.status_code, 302)  # Redirect to login
        
        # Test with regular user
        client.login(username='regularuser', password='testpass123')
        response = client.get(reverse('super_admin_api_dashboard_stats'))
        self.assertEqual(response.status_code, 403)  # PermissionDenied
        
        # Test with Super Admin
        client.logout()
        client.login(username='superadmin', password='testpass123')
        response = client.get(reverse('super_admin_api_dashboard_stats'))
        self.assertEqual(response.status_code, 200)
        
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('stats', data)
    
    def test_api_system_health(self):
        """Test system health API endpoint"""
        client = Client()
        client.login(username='superadmin', password='testpass123')
        
        response = client.get(reverse('super_admin_api_system_health'))
        self.assertEqual(response.status_code, 200)
        
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('health', data)
        self.assertIn('overall_health', data['health'])


class SuperAdminIntegrationTests(TestCase):
    """Integration tests for Super Admin system"""
    
    def setUp(self):
        """Set up comprehensive test data"""
        self.super_admin = User.objects.create_superuser(
            username='superadmin', email='superadmin@test.com', password='testpass123'
        )
        
        self.user1 = User.objects.create_user(
            username='user1', email='user1@test.com', password='testpass123'
        )
        
        self.user2 = User.objects.create_user(
            username='user2', email='user2@test.com', password='testpass123'
        )
        
        self.broker1 = Broker.objects.create(
            user=self.user1,
            office_name='Broker 1',
            phone='1111111111',
            role=Broker.ROLE_MAIN
        )
        
        self.broker2 = Broker.objects.create(
            user=self.user2,
            office_name='Broker 2',
            phone='2222222222',
            role=Broker.ROLE_MAIN
        )
        
        DashboardStats.get_or_create_stats('broker', self.broker1.id, self.user1)
        DashboardStats.get_or_create_stats('broker', self.broker2.id, self.user2)
    
    def test_complete_super_admin_workflow(self):
        """Test complete Super Admin workflow"""
        client = Client()
        client.login(username='superadmin', password='testpass123')
        
        # 1. Access overview
        response = client.get(reverse('super_admin_overview'))
        self.assertEqual(response.status_code, 200)
        
        # 2. View all dashboards
        response = client.get(reverse('super_admin_dashboards'))
        self.assertEqual(response.status_code, 200)
        
        # 3. View specific dashboard
        response = client.get(reverse('super_admin_dashboard_detail', args=['broker', self.broker1.id]))
        self.assertEqual(response.status_code, 200)
        
        # 4. Start view-only mode
        response = client.post(
            reverse('start_view_only_mode', args=['broker', self.broker1.id]),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        
        # 5. Check audit log
        response = client.get(reverse('super_admin_audit_log'))
        self.assertEqual(response.status_code, 200)
        
        # 6. View sessions
        response = client.get(reverse('super_admin_sessions'))
        self.assertEqual(response.status_code, 200)
    
    def test_data_isolation_enforcement(self):
        """Test that data isolation is properly enforced"""
        # This would require testing the actual view logic
        # For now, we test the model-level isolation
        self.assertEqual(self.broker1.user, self.user1)
        self.assertEqual(self.broker2.user, self.user2)
        
        # Ensure each broker has their own stats
        stats1 = DashboardStats.objects.get(dashboard_type='broker', dashboard_id=self.broker1.id)
        stats2 = DashboardStats.objects.get(dashboard_type='broker', dashboard_id=self.broker2.id)
        
        self.assertEqual(stats1.owner, self.user1)
        self.assertEqual(stats2.owner, self.user2)