"""
Auction System Integration Tests
يغطي: Auction, AutoBid, Bidding Workflow
"""

from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

from .models import (
    Property, Broker, Auction, Bid, AutoBid,
    AuctionParticipant, AuctionNotification
)


class AuctionModelTest(TestCase):
    """Test Auction model functionality"""
    
    def setUp(self):
        self.user = User.objects.create_user('testuser', 'test@example.com', 'pass123')
        self.broker = Broker.objects.create(user=self.user, phone='07712345678')
        self.property = Property.objects.create(
            title='Test Property',
            type='apartment',
            price=100000000,
            owner=self.user
        )
        self.auction = Auction.objects.create(
            property=self.property,
            broker=self.broker,
            start_price=Decimal('100000000'),
            start_time=timezone.now(),
            end_time=timezone.now() + timedelta(hours=24),
            status='active'
        )
    
    def test_auction_creation(self):
        """Test auction creation"""
        self.assertEqual(self.auction.status, 'active')
        self.assertEqual(self.auction.start_price, Decimal('100000000'))
    
    def test_auction_is_active(self):
        """Test auction active status"""
        self.assertTrue(self.auction.is_active())
    
    def test_auction_ended(self):
        """Test auction ended status"""
        self.auction.end_time = timezone.now() - timedelta(hours=1)
        self.auction.save()
        self.assertFalse(self.auction.is_active())


class BidModelTest(TestCase):
    """Test Bid model functionality"""
    
    def setUp(self):
        self.user1 = User.objects.create_user('user1', 'user1@example.com', 'pass123')
        self.user2 = User.objects.create_user('user2', 'user2@example.com', 'pass123')
        self.broker = Broker.objects.create(user=self.user1, phone='07712345678')
        self.property = Property.objects.create(
            title='Test Property',
            type='apartment',
            price=100000000,
            owner=self.user1
        )
        self.auction = Auction.objects.create(
            property=self.property,
            broker=self.broker,
            start_price=Decimal('100000000'),
            start_time=timezone.now(),
            end_time=timezone.now() + timedelta(hours=24),
            status='active'
        )
    
    def test_bid_creation(self):
        """Test bid creation"""
        bid = Bid.objects.create(
            auction=self.auction,
            user=self.user2,
            amount=Decimal('110000000')
        )
        self.assertEqual(bid.amount, Decimal('110000000'))
        self.assertEqual(bid.user, self.user2)


class AutoBidTest(TestCase):
    """Test AutoBid functionality"""
    
    def setUp(self):
        self.user1 = User.objects.create_user('user1', 'user1@example.com', 'pass123')
        self.user2 = User.objects.create_user('user2', 'user2@example.com', 'pass123')
        self.broker = Broker.objects.create(user=self.user1, phone='07712345678')
        self.property = Property.objects.create(
            title='Test Property',
            type='apartment',
            price=100000000,
            owner=self.user1
        )
        self.auction = Auction.objects.create(
            property=self.property,
            broker=self.broker,
            start_price=Decimal('100000000'),
            start_time=timezone.now(),
            end_time=timezone.now() + timedelta(hours=24),
            status='active'
        )
    
    def test_auto_bid_creation(self):
        """Test auto bid creation"""
        auto_bid = AutoBid.objects.create(
            user=self.user2,
            auction=self.auction,
            max_amount=Decimal('150000000'),
            increment=Decimal('5000000')
        )
        self.assertEqual(auto_bid.max_amount, Decimal('150000000'))
        self.assertEqual(auto_bid.increment, Decimal('5000000'))
    
    def test_auto_bid_is_active(self):
        """Test auto bid active status"""
        auto_bid = AutoBid.objects.create(
            user=self.user2,
            auction=self.auction,
            max_amount=Decimal('150000000'),
            increment=Decimal('5000000'),
            is_active=True
        )
        self.assertTrue(auto_bid.is_active)


class AuctionParticipantTest(TestCase):
    """Test AuctionParticipant functionality"""
    
    def setUp(self):
        self.user = User.objects.create_user('testuser', 'test@example.com', 'pass123')
        self.broker = Broker.objects.create(user=self.user, phone='07712345678')
        self.property = Property.objects.create(
            title='Test Property',
            type='apartment',
            price=100000000,
            owner=self.user
        )
        self.auction = Auction.objects.create(
            property=self.property,
            broker=self.broker,
            start_price=Decimal('100000000'),
            start_time=timezone.now(),
            end_time=timezone.now() + timedelta(hours=24),
            status='active'
        )
    
    def test_participant_creation(self):
        """Test auction participant creation"""
        participant = AuctionParticipant.objects.create(
            auction=self.auction,
            user=self.user,
            status='approved'
        )
        self.assertEqual(participant.status, 'approved')


class AuctionAPITest(TestCase):
    """Test auction API endpoints"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user('testuser', 'test@example.com', 'pass123')
        self.broker = Broker.objects.create(user=self.user, phone='07712345678')
        self.property = Property.objects.create(
            title='Test Property',
            type='apartment',
            price=100000000,
            owner=self.user
        )
        self.auction = Auction.objects.create(
            property=self.property,
            broker=self.broker,
            start_price=Decimal('100000000'),
            start_time=timezone.now(),
            end_time=timezone.now() + timedelta(hours=24),
            status='active'
        )
    
    def test_auction_list(self):
        """Test GET /auctions/"""
        response = self.client.get('/auctions/')
        self.assertIn(response.status_code, [200, 301, 302])
    
    def test_auction_detail(self):
        """Test GET /auctions/{id}/"""
        response = self.client.get(f'/auctions/{self.auction.id}/')
        self.assertIn(response.status_code, [200, 301, 302])
