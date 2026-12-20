"""
Permissions & Roles Tests
يغطي: Role, UserRole, PermissionLog, RBAC
"""

from django.test import TestCase
from django.contrib.auth.models import User

from .models import Role, UserRole, PermissionLog


class RoleModelTest(TestCase):
    """Test Role model"""
    
    def test_role_creation(self):
        """Test role creation"""
        role = Role.objects.create(
            name='admin',
            description='Administrator role',
            permissions={'can_add_properties': True, 'can_delete_properties': True}
        )
        self.assertEqual(role.name, 'admin')
        self.assertTrue(role.permissions['can_add_properties'])
    
    def test_role_str(self):
        """Test role string representation"""
        role = Role.objects.create(
            name='broker',
            description='Broker role'
        )
        self.assertIn('broker', str(role))


class UserRoleTest(TestCase):
    """Test UserRole model"""
    
    def setUp(self):
        self.user = User.objects.create_user('testuser', 'test@example.com', 'pass123')
        self.role = Role.objects.create(
            name='broker',
            description='Broker role'
        )
    
    def test_user_role_assignment(self):
        """Test user role assignment"""
        user_role = UserRole.objects.create(
            user=self.user,
            role=self.role
        )
        self.assertEqual(user_role.user, self.user)
        self.assertEqual(user_role.role, self.role)
    
    def test_user_role_active(self):
        """Test user role active status"""
        user_role = UserRole.objects.create(
            user=self.user,
            role=self.role,
            is_active=True
        )
        self.assertTrue(user_role.is_active)


class PermissionLogTest(TestCase):
    """Test PermissionLog model"""
    
    def setUp(self):
        self.user = User.objects.create_user('testuser', 'test@example.com', 'pass123')
    
    def test_permission_log_creation(self):
        """Test permission log creation"""
        log = PermissionLog.objects.create(
            user=self.user,
            action='add_property',
            resource='Property',
            resource_id=1,
            granted=True
        )
        self.assertEqual(log.user, self.user)
        self.assertEqual(log.action, 'add_property')
        self.assertTrue(log.granted)
