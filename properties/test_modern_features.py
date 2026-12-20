"""
Tests for Modern Property System Features
اختبارات للميزات الجديدة في نظام العقارات
"""

from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal
from .models import Property, PropertyLike, PropertySave
from .analytics_utils import PropertyView
from .property_analytics import (
    PropertyAnalytics,
    PropertyPricePredictor,
    PropertyViewTracker,
    PropertyComparisonEngine
)
from .advanced_search_engine import SmartSearchEngine, FilterBuilder


class PropertyAnalyticsTestCase(TestCase):
    """Test cases for Property Analytics"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.property = Property.objects.create(
            title='شقة فاخرة في الكرادة',
            description='شقة جميلة مع جميع المرافق',
            type='apartment',
            governorate='baghdad',
            city='بغداد',
            district='الكرادة',
            location='بغداد - الكرادة',
            price=Decimal('80000000'),
            area=Decimal('120'),
            bedrooms=3,
            bathrooms=2,
            status='published',
            created_at=timezone.now()
        )
    
    def test_property_score_calculation(self):
        """Test property score calculation"""
        analytics = PropertyAnalytics(self.property)
        score = analytics.get_property_score()
        
        self.assertIsInstance(score, int)
        self.assertGreaterEqual(score, 0)
        self.assertLessEqual(score, 100)
    
    def test_market_analysis(self):
        """Test market analysis"""
        analytics = PropertyAnalytics(self.property)
        analysis = analytics.get_market_analysis()
        
        self.assertIn('similar_count', analysis)
        self.assertIn('price_position', analysis)
        self.assertIn('demand_level', analysis)
        self.assertIn('market_trend', analysis)
    
    def test_performance_metrics(self):
        """Test performance metrics"""
        analytics = PropertyAnalytics(self.property)
        metrics = analytics.get_performance_metrics()
        
        self.assertIn('days_active', metrics)
        self.assertIn('views_count', metrics)
        self.assertIn('engagement_rate', metrics)
        self.assertIn('conversion_rate', metrics)
    
    def test_recommendations(self):
        """Test recommendations generation"""
        analytics = PropertyAnalytics(self.property)
        recommendations = analytics.get_recommendations()
        
        self.assertIsInstance(recommendations, list)
        for rec in recommendations:
            self.assertIn('type', rec)
            self.assertIn('category', rec)
            self.assertIn('title', rec)
            self.assertIn('priority', rec)
    
    def test_platform_insights(self):
        """Test platform insights"""
        insights = PropertyAnalytics.get_platform_insights()
        
        self.assertIn('total_properties', insights)
        self.assertIn('active_this_week', insights)
        self.assertIn('growth_rate', insights)


class SmartSearchEngineTestCase(TestCase):
    """Test cases for Smart Search Engine"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Create test properties
        for i in range(10):
            Property.objects.create(
                title=f'شقة {i+1}',
                description=f'وصف الشقة {i+1}',
                type='apartment',
                governorate='baghdad',
                city='بغداد',
                district='الكرادة',
                location='بغداد - الكرادة',
                price=Decimal(f'{70000000 + i*5000000}'),
                area=Decimal(f'{100 + i*10}'),
                bedrooms=3,
                bathrooms=2,
                status='published'
            )
    
    def test_basic_search(self):
        """Test basic search functionality"""
        engine = SmartSearchEngine(query_text='شقة')
        results = engine.search()
        
        self.assertGreater(results.count(), 0)
    
    def test_location_search(self):
        """Test location-based search"""
        engine = SmartSearchEngine(query_text='شقة في بغداد')
        results = engine.search()
        
        self.assertGreater(results.count(), 0)
        for prop in results:
            self.assertEqual(prop.governorate, 'baghdad')
    
    def test_price_range_extraction(self):
        """Test price range extraction from query"""
        engine = SmartSearchEngine(query_text='شقة أقل من 100000000')
        price_range = engine._extract_price_range('شقة أقل من 100000000')
        
        self.assertIn('max', price_range)
        self.assertEqual(price_range['max'], Decimal('100000000'))
    
    def test_rooms_extraction(self):
        """Test rooms extraction from query"""
        engine = SmartSearchEngine(query_text='شقة 3 غرف')
        rooms = engine._extract_rooms('شقة 3 غرف')
        
        self.assertEqual(rooms, 3)
    
    def test_filters_application(self):
        """Test filters application"""
        filters = {
            'governorate': 'baghdad',
            'property_type': 'apartment',
            'min_price': 70000000,
            'max_price': 90000000
        }
        
        engine = SmartSearchEngine(query_text='', filters=filters)
        results = engine.search()
        
        for prop in results:
            self.assertEqual(prop.governorate, 'baghdad')
            self.assertEqual(prop.type, 'apartment')
            self.assertGreaterEqual(prop.price, Decimal('70000000'))
            self.assertLessEqual(prop.price, Decimal('90000000'))
    
    def test_search_suggestions(self):
        """Test search suggestions"""
        engine = SmartSearchEngine(query_text='شقة')
        suggestions = engine.get_suggestions()
        
        self.assertIsInstance(suggestions, list)


class PropertyPricePredictorTestCase(TestCase):
    """Test cases for Property Price Predictor"""
    
    def setUp(self):
        """Set up test data"""
        # Create properties with known prices
        for i in range(20):
            Property.objects.create(
                title=f'شقة {i+1}',
                type='apartment',
                governorate='baghdad',
                district='الكرادة',
                location='بغداد',
                price=Decimal(f'{75000000 + i*1000000}'),
                area=Decimal('120'),
                bedrooms=3,
                status='published'
            )
    
    def test_price_prediction(self):
        """Test price prediction"""
        prediction = PropertyPricePredictor.predict_price(
            governorate='baghdad',
            property_type='apartment',
            area=120,
            rooms=3
        )
        
        self.assertIsNotNone(prediction)
        self.assertIn('predicted_price', prediction)
        self.assertIn('min_price', prediction)
        self.assertIn('max_price', prediction)
        self.assertIn('confidence', prediction)
    
    def test_price_trends(self):
        """Test price trends analysis"""
        trends = PropertyPricePredictor.get_price_trends(
            governorate='baghdad',
            property_type='apartment',
            months=6
        )
        
        if trends:
            self.assertIn('trends', trends)
            self.assertIn('overall_trend', trends)
            self.assertIn('change_percentage', trends)


class PropertyViewTrackerTestCase(TestCase):
    """Test cases for Property View Tracker"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.property = Property.objects.create(
            title='شقة للبيع',
            type='apartment',
            governorate='baghdad',
            district='الكرادة',
            location='بغداد',
            price=Decimal('80000000'),
            status='published'
        )
    
    def test_track_view(self):
        """Test view tracking"""
        PropertyViewTracker.track_view(
            self.property,
            user=self.user,
            ip_address='192.168.1.1',
            user_agent='Test Browser'
        )
        
        views = PropertyView.objects.filter(property=self.property)
        self.assertEqual(views.count(), 1)
    
    def test_view_analytics(self):
        """Test view analytics"""
        # Create some views
        for i in range(10):
            PropertyViewTracker.track_view(
                self.property,
                ip_address=f'192.168.1.{i}',
                user_agent='Test Browser'
            )
        
        analytics = PropertyViewTracker.get_view_analytics(self.property, days=7)
        
        self.assertIn('total_views', analytics)
        self.assertIn('unique_ips', analytics)
        self.assertIn('views_by_day', analytics)
        self.assertEqual(analytics['total_views'], 10)


class PropertyComparisonEngineTestCase(TestCase):
    """Test cases for Property Comparison Engine"""
    
    def setUp(self):
        """Set up test data"""
        self.properties = []
        for i in range(4):
            prop = Property.objects.create(
                title=f'عقار {i+1}',
                type='apartment',
                governorate='baghdad',
                district='الكرادة',
                location='بغداد',
                price=Decimal(f'{70000000 + i*10000000}'),
                area=Decimal(f'{100 + i*20}'),
                bedrooms=3 + i,
                bathrooms=2,
                status='published'
            )
            self.properties.append(prop.id)
    
    def test_property_comparison(self):
        """Test property comparison"""
        comparison = PropertyComparisonEngine.compare_properties(self.properties)
        
        self.assertIsNotNone(comparison)
        self.assertIn('properties', comparison)
        self.assertEqual(len(comparison['properties']), 4)
        
        for prop_data in comparison['properties']:
            self.assertIn('property', prop_data)
            self.assertIn('score', prop_data)
            self.assertIn('highlights', prop_data)


class FilterBuilderTestCase(TestCase):
    """Test cases for Filter Builder"""
    
    def setUp(self):
        """Set up test data"""
        for i in range(30):
            Property.objects.create(
                title=f'عقار {i+1}',
                type='apartment' if i % 2 == 0 else 'house',
                governorate='baghdad' if i % 3 == 0 else 'basra',
                district='العقار',
                location='بغداد',
                price=Decimal(f'{50000000 + i*2000000}'),
                area=Decimal(f'{100 + i*5}'),
                bedrooms=2 + (i % 4),
                status='published',
                has_garden=i % 2 == 0,
                has_parking=i % 3 == 0
            )
    
    def test_get_available_filters(self):
        """Test getting available filters"""
        filters = FilterBuilder.get_available_filters()
        
        self.assertIn('governorates', filters)
        self.assertIn('property_types', filters)
        self.assertIn('price_stats', filters)
        self.assertIn('area_stats', filters)
        self.assertIn('room_options', filters)
        self.assertIn('features', filters)
    
    def test_build_price_ranges(self):
        """Test building price ranges"""
        ranges = FilterBuilder.build_price_ranges(
            governorate='baghdad',
            property_type='apartment'
        )
        
        self.assertIsInstance(ranges, list)
        for range_item in ranges:
            self.assertIn('min', range_item)
            self.assertIn('max', range_item)
            self.assertIn('count', range_item)


class ModernAPITestCase(TestCase):
    """Test cases for Modern API"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.property = Property.objects.create(
            title='شقة للبيع',
            description='شقة جميلة',
            type='apartment',
            governorate='baghdad',
            district='الكرادة',
            location='بغداد',
            price=Decimal('80000000'),
            area=Decimal('120'),
            bedrooms=3,
            status='published'
        )
    
    def test_properties_list_api(self):
        """Test properties list API"""
        response = self.client.get('/api/v1/properties/')
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        self.assertTrue(data['success'])
        self.assertIn('data', data)
        self.assertIn('pagination', data)
    
    def test_property_detail_api(self):
        """Test property detail API"""
        response = self.client.get(f'/api/v1/properties/{self.property.id}/')
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        self.assertTrue(data['success'])
        self.assertIn('data', data)
        self.assertEqual(data['data']['id'], self.property.id)
    
    def test_property_like_api(self):
        """Test property like API"""
        self.client.force_login(self.user)
        response = self.client.post(f'/api/v1/properties/{self.property.id}/like/')
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        self.assertTrue(data['success'])
        self.assertTrue(data['data']['liked'])
    
    def test_property_save_api(self):
        """Test property save API"""
        self.client.force_login(self.user)
        response = self.client.post(f'/api/v1/properties/{self.property.id}/save/')
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        self.assertTrue(data['success'])
        self.assertTrue(data['data']['saved'])
    
    def test_search_suggestions_api(self):
        """Test search suggestions API"""
        response = self.client.get('/api/v1/search/suggestions/?q=شقة')
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        self.assertTrue(data['success'])
        self.assertIn('suggestions', data['data'])
    
    def test_filters_api(self):
        """Test filters API"""
        response = self.client.get('/api/v1/search/filters/')
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        self.assertTrue(data['success'])
        self.assertIn('governorates', data['data'])
        self.assertIn('property_types', data['data'])
    
    def test_property_statistics_api(self):
        """Test property statistics API"""
        response = self.client.get('/api/v1/statistics/')
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        
        self.assertTrue(data['success'])
        self.assertIn('total_properties', data['data'])


def run_all_tests():
    """
    Run all tests and print results
    Usage: python manage.py shell < test_modern_features.py
    """
    import unittest
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test cases
    suite.addTests(loader.loadTestsFromTestCase(PropertyAnalyticsTestCase))
    suite.addTests(loader.loadTestsFromTestCase(SmartSearchEngineTestCase))
    suite.addTests(loader.loadTestsFromTestCase(PropertyPricePredictorTestCase))
    suite.addTests(loader.loadTestsFromTestCase(PropertyViewTrackerTestCase))
    suite.addTests(loader.loadTestsFromTestCase(PropertyComparisonEngineTestCase))
    suite.addTests(loader.loadTestsFromTestCase(FilterBuilderTestCase))
    suite.addTests(loader.loadTestsFromTestCase(ModernAPITestCase))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print(f"Tests Run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print("="*70)
    
    return result


if __name__ == '__main__':
    run_all_tests()
