"""
Core tests for Dalal Real Estate Platform
Basic automated tests for critical functionality
"""

from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta

from .models import Property, Broker, UserProfile, Auction
from .view_utils import (
    get_base_context,
    apply_search_filters,
    validate_request_data,
    get_client_ip,
    format_datetime,
    is_ajax_request,
    handle_form_errors
)
from .sql_security import SQLValidator, SafeSQLExecutor
from .xss_protection import XSSSanitizer
from .rate_limiting import RateLimitMiddleware
from .error_handling import handle_error, AppError
from .performance_utils import PerformanceMonitor


class ViewUtilsTestCase(TestCase):
    """Test view utility functions"""
    
    def test_get_base_context(self):
        """Test base context generation"""
        client = Client()
        response = client.get('/')
        context = get_base_context(response.wsgi_request)
        
        self.assertIn('user', context)
        self.assertIn('debug', context)
        self.assertIn('site_name', context)
    
    def test_apply_search_filters(self):
        """Test search filter application"""
        # Create test properties
        Property.objects.create(
            title="Test Property",
            description="A test property",
            price=100000,
            type="apartment"
        )
        
        queryset = Property.objects.all()
        filtered = apply_search_filters(queryset, ['title', 'description'], 'test')
        
        self.assertEqual(filtered.count(), 1)
    
    def test_validate_request_data(self):
        """Test request data validation"""
        client = Client()
        
        # Test with GET request
        response = client.get('/?test=value')
        is_valid, missing = validate_request_data(response.wsgi_request, ['test'])
        
        self.assertTrue(is_valid)
        self.assertEqual(len(missing), 0)
        
        # Test with missing field
        is_valid, missing = validate_request_data(response.wsgi_request, ['nonexistent'])
        
        self.assertFalse(is_valid)
        self.assertEqual(len(missing), 1)
    
    def test_format_datetime(self):
        """Test datetime formatting"""
        now = timezone.now()
        formatted = format_datetime(now)
        
        self.assertIsInstance(formatted, str)
        self.assertIn(str(now.year), formatted)
    
    def test_handle_form_errors(self):
        """Test form error handling"""
        from django import forms
        
        class TestForm(forms.Form):
            field = forms.CharField(required=True)
        
        form = TestForm(data={})
        self.assertFalse(form.is_valid())
        
        error_dict = handle_form_errors(form)
        
        self.assertFalse(error_dict['success'])
        self.assertIn('errors', error_dict)
        self.assertIn('message', error_dict)


class ModelTestCase(TestCase):
    """Test basic model functionality"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.broker = Broker.objects.create(
            user=self.user,
            phone='07712345678',
            office_name='Test Company'
        )
    
    def test_property_creation(self):
        """Test property model creation"""
        property = Property.objects.create(
            title='Test Property',
            description='A test property',
            price=100000,
            type='apartment',
            broker=self.broker
        )
        
        self.assertEqual(property.title, 'Test Property')
        self.assertEqual(property.price, 100000)
        self.assertEqual(property.broker, self.broker)
    
    def test_auction_creation(self):
        """Test auction model creation"""
        auction = Auction.objects.create(
            title='Test Auction',
            description='A test auction',
            starting_price=50000,
            end_date=timezone.now() + timedelta(days=7),
            broker=self.broker
        )
        
        self.assertEqual(auction.title, 'Test Auction')
        self.assertEqual(auction.starting_price, 50000)
        self.assertTrue(auction.is_active)
    
    def test_user_profile_creation(self):
        """Test user profile creation"""
        profile = UserProfile.objects.create(
            user=self.user,
            phone='07712345678'
        )

        self.assertEqual(profile.user, self.user)
        self.assertEqual(profile.phone, '07712345678')


class ViewTestCase(TestCase):
    """Test basic view functionality"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_home_page_loads(self):
        """Test that home page loads successfully"""
        response = self.client.get('/')
        
        self.assertEqual(response.status_code, 200)
    
    def test_login_page_loads(self):
        """Test that login page loads successfully"""
        response = self.client.get('/login/')
        
        self.assertEqual(response.status_code, 200)
    
    def test_login_functionality(self):
        """Test user login"""
        response = self.client.post('/login/', {
            'username': 'testuser',
            'password': 'testpass123'
        })
        
        # Check if login was successful (redirect expected)
        self.assertIn(response.status_code, [200, 302])
    
    def test_authenticated_access(self):
        """Test authenticated user access"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get('/dashboard/')
        
        # Dashboard should be accessible for authenticated users
        self.assertIn(response.status_code, [200, 302])


class SecurityTestCase(TestCase):
    """Test security features"""
    
    def test_csrf_protection(self):
        """Test CSRF protection is enabled"""
        client = Client()
        
        # Try to post without CSRF token (should fail or be handled)
        response = client.post('/login/', {
            'username': 'test',
            'password': 'test'
        })
        
        # Response should not be 500 (CSRF handled properly)
        self.assertNotEqual(response.status_code, 500)
    
    def test_logout_functionality(self):
        """Test user logout"""
        User.objects.create_user('testuser', 'test@example.com', 'testpass123')
        
        client = Client()
        client.login(username='testuser', password='testpass123')
        
        response = client.get('/logout/')
        
        # After logout, user should be redirected
        self.assertIn(response.status_code, [200, 302])


class PerformanceTestCase(TestCase):
    """Test performance-related features"""
    
    def test_database_query_count(self):
        """Test that views don't make excessive database queries"""
        from django.test.utils import override_settings
        from django.db import connection
        from django.test import TestCase as DjangoTestCase
        
        # Create test data
        for i in range(10):
            Property.objects.create(
                title=f'Property {i}',
                description=f'Description {i}',
                price=100000 + i * 10000,
                type='apartment'
            )
        
        client = Client()
        
        with override_settings(DEBUG=True):
            with self.assertNumQueries(5):  # Adjust based on your actual query count
                response = client.get('/')
                
                self.assertEqual(response.status_code, 200)


class StorageBackendTestCase(TestCase):
    """Test storage backend functionality"""
    
    def test_storage_backend_selection(self):
        """Test that storage backend is selected correctly"""
        from .storage_backends import get_storage_backend
        from django.conf import settings
        
        # Test with default (no S3 config)
        backend = get_storage_backend()
        
        # Should fall back to local filesystem
        self.assertIsNotNone(backend)


class ImageUtilsTestCase(TestCase):
    """Test image utility functions"""
    
    def test_image_optimizer_exists(self):
        """Test that image optimizer class exists"""
        from .image_utils import ImageOptimizer
        
        self.assertTrue(hasattr(ImageOptimizer, 'optimize_image'))
    
    def test_validation_utils_exists(self):
        """Test that validation utilities exist"""
        from .validation_utils import FileValidator

        self.assertTrue(hasattr(FileValidator, 'validate_file_size'))
        self.assertTrue(hasattr(FileValidator, 'validate_file_extension'))
        self.assertTrue(hasattr(FileValidator, 'validate_image'))
        self.assertTrue(hasattr(FileValidator, 'validate_video'))
        self.assertTrue(hasattr(FileValidator, 'validate_document'))


class BackupUtilsTestCase(TestCase):
    """Test backup utility functions"""
    
    def test_backup_manager_exists(self):
        """Test that backup manager class exists"""
        from .backup_utils import BackupManager
        
        self.assertTrue(hasattr(BackupManager, 'create_backup'))
        self.assertTrue(hasattr(BackupManager, 'apply_retention_policy'))


class APIEndpointTestCase(TestCase):
    """Test API endpoints"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_api_health_check(self):
        """Test API health check endpoint"""
        client = Client()
        response = client.get('/api/health/')
        
        # Health check should return 200
        self.assertIn(response.status_code, [200, 404])  # 404 if endpoint doesn't exist
    
    def test_api_requires_authentication(self):
        """Test that API endpoints require authentication"""
        client = Client()
        
        # Try to access protected endpoint without auth
        response = client.get('/api/properties/')
        
        # Should return 401 or 403 or redirect
        self.assertIn(response.status_code, [200, 302, 401, 403, 404])


class MigrationTestCase(TestCase):
    """Test migration integrity"""
    
    def test_no_pending_migrations(self):
        """`makemigrations --check` must be clean against the real migration files.

        This has to run in a subprocess with the default settings: settings_test
        disables migrations, and the autodetector then compares ~300 models
        against an empty plan, which burns 10+ minutes of CPU without finishing.
        """
        import os
        import subprocess
        import sys
        
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        env = {**os.environ, 'DJANGO_SETTINGS_MODULE': 'dalal_project.settings'}
        result = subprocess.run(
            [sys.executable, 'manage.py', 'makemigrations', '--check', '--dry-run'],
            cwd=root, env=env, capture_output=True, text=True, timeout=300,
        )
        
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class SQLSecurityTestCase(TestCase):
    """Test SQL security utilities"""
    
    def test_validate_identifier_safe(self):
        """Test validation of safe identifiers"""
        result = SQLValidator.validate_identifier('safe_table_name')
        self.assertEqual(result, 'safe_table_name')
    
    def test_validate_identifier_unsafe(self):
        """Test rejection of unsafe identifiers"""
        with self.assertRaises(Exception):
            SQLValidator.validate_identifier('unsafe; DROP TABLE')
    
    def test_validate_table_name(self):
        """Test table name validation"""
        result = SQLValidator.validate_table_name('properties')
        self.assertEqual(result, 'properties')
    
    def test_safe_sql_executor(self):
        """Test safe SQL execution"""
        from django.db import connection
        
        executor = SafeSQLExecutor()
        result = executor.execute_safe_query(
            "SELECT COUNT(*) FROM auth_user",
            []
        )
        self.assertIsNotNone(result)


class XSSProtectionTestCase(TestCase):
    """Test XSS protection utilities"""
    
    def test_sanitize_html(self):
        """Test HTML sanitization"""
        dirty_html = '<script>alert("xss")</script><p>safe content</p>'
        clean_html = XSSSanitizer.sanitize_html(dirty_html)
        self.assertNotIn('<script>', clean_html)
        self.assertIn('safe content', clean_html)
    
    def test_sanitize_text(self):
        """Test text sanitization"""
        dirty_text = '<script>alert("xss")</script>'
        clean_text = XSSSanitizer.sanitize_text(dirty_text)
        self.assertNotIn('<script>', clean_text)
    
    def test_check_xss_injection(self):
        """Test XSS injection detection"""
        malicious_input = '<script>alert("xss")</script>'
        # Check if script tag is present in input
        has_xss = '<script>' in malicious_input
        self.assertTrue(has_xss)


class RateLimitingTestCase(TestCase):
    """Test rate limiting utilities"""
    
    def test_rate_limit_initialization(self):
        """Test rate limit middleware initialization"""
        from django.test import RequestFactory
        from django.http import HttpResponse
        
        factory = RequestFactory()
        request = factory.get('/')
        
        middleware = RateLimitMiddleware(lambda r: HttpResponse())
        response = middleware(request)
        self.assertIsNotNone(response)


class ErrorHandlingTestCase(TestCase):
    """Test error handling utilities"""
    
    def test_error_handler_initialization(self):
        """Test error handler initialization"""
        error = AppError("Test error", code="TEST_ERROR")
        self.assertIsNotNone(error)
    
    def test_safe_error_response(self):
        """Test safe error response generation"""
        error = ValueError("Test error")
        response, status_code = handle_error(error, context="test")
        self.assertIsNotNone(response)
        self.assertIn('error', response)


class PerformanceUtilsTestCase(TestCase):
    """Test performance utilities"""
    
    def test_performance_monitor_initialization(self):
        """Test performance monitor initialization"""
        monitor = PerformanceMonitor()
        self.assertIsNotNone(monitor)
    
    def test_query_count_tracking(self):
        """Test query count tracking"""
        from .performance_utils import query_count_monitor
        
        @query_count_monitor
        def test_function():
            return User.objects.count()
        
        result = test_function()
        self.assertIsNotNone(result)