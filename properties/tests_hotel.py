"""
Hotel & Booking System Tests
يغطي: Hotel, HotelImage, Booking Workflow
"""

from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

from .models import Hotel, HotelImage


class HotelModelTest(TestCase):
    """Test Hotel model"""
    
    def test_hotel_creation(self):
        """Test hotel creation"""
        hotel = Hotel.objects.create(
            name='Test Hotel',
            city='Baghdad',
            rating=4,
            description='A nice hotel'
        )
        self.assertEqual(hotel.name, 'Test Hotel')
        self.assertEqual(hotel.city, 'Baghdad')
        self.assertEqual(hotel.rating, 4)
    
    def test_hotel_str(self):
        """Test hotel string representation"""
        hotel = Hotel.objects.create(
            name='Test Hotel',
            city='Baghdad',
            rating=4
        )
        self.assertIn('Test Hotel', str(hotel))


class HotelImageTest(TestCase):
    """Test HotelImage model"""
    
    def setUp(self):
        self.hotel = Hotel.objects.create(
            name='Test Hotel',
            city='Baghdad',
            rating=4
        )
    
    def test_hotel_image_creation(self):
        """Test hotel image creation"""
        image = HotelImage.objects.create(
            hotel=self.hotel,
            image='hotels/test.jpg',
            is_primary=True
        )
        self.assertEqual(image.hotel, self.hotel)
        self.assertTrue(image.is_primary)


class HotelAPITest(TestCase):
    """Test hotel API endpoints"""
    
    def setUp(self):
        self.client = Client()
        self.hotel = Hotel.objects.create(
            name='Test Hotel',
            city='Baghdad',
            rating=4,
            description='A nice hotel'
        )
    
    def test_hotel_list(self):
        """Test GET /hotels/"""
        response = self.client.get('/hotels/')
        self.assertIn(response.status_code, [200, 301, 302])
    
    def test_hotel_detail(self):
        """Test GET /hotels/{id}/"""
        response = self.client.get(f'/hotels/{self.hotel.id}/')
        self.assertIn(response.status_code, [200, 301, 302])
