"""
Payment & Financial System Tests
يغطي: Payment, FinancialTransaction, Wallet
"""

from django.test import TestCase
from django.contrib.auth.models import User
from decimal import Decimal

from .models import Payment, FinancialTransaction, OfficeWallet, WalletTransaction


class PaymentModelTest(TestCase):
    """Test Payment model"""
    
    def setUp(self):
        self.user = User.objects.create_user('testuser', 'test@example.com', 'pass123')
    
    def test_payment_creation(self):
        """Test payment creation"""
        payment = Payment.objects.create(
            user=self.user,
            amount=Decimal('100000'),
            currency='IQD',
            status='pending'
        )
        self.assertEqual(payment.amount, Decimal('100000'))
        self.assertEqual(payment.status, 'pending')
    
    def test_payment_status_transitions(self):
        """Test payment status transitions"""
        payment = Payment.objects.create(
            user=self.user,
            amount=Decimal('100000'),
            currency='IQD',
            status='pending'
        )
        
        # Pending to completed
        payment.status = 'completed'
        payment.save()
        self.assertEqual(payment.status, 'completed')


class FinancialTransactionTest(TestCase):
    """Test FinancialTransaction model"""
    
    def setUp(self):
        self.user = User.objects.create_user('testuser', 'test@example.com', 'pass123')
    
    def test_transaction_creation(self):
        """Test transaction creation"""
        transaction = FinancialTransaction.objects.create(
            user=self.user,
            amount=Decimal('50000'),
            transaction_type='credit',
            description='Test transaction'
        )
        self.assertEqual(transaction.amount, Decimal('50000'))
        self.assertEqual(transaction.transaction_type, 'credit')


class OfficeWalletTest(TestCase):
    """Test OfficeWallet model"""
    
    def test_wallet_creation(self):
        """Test wallet creation"""
        wallet = OfficeWallet.objects.create(
            balance=Decimal('1000000'),
            currency='IQD'
        )
        self.assertEqual(wallet.balance, Decimal('1000000'))
    
    def test_wallet_balance_update(self):
        """Test wallet balance update"""
        wallet = OfficeWallet.objects.create(
            balance=Decimal('1000000'),
            currency='IQD'
        )
        wallet.balance = Decimal('1500000')
        wallet.save()
        self.assertEqual(wallet.balance, Decimal('1500000'))


class WalletTransactionTest(TestCase):
    """Test WalletTransaction model"""
    
    def setUp(self):
        self.wallet = OfficeWallet.objects.create(
            balance=Decimal('1000000'),
            currency='IQD'
        )
    
    def test_wallet_transaction_creation(self):
        """Test wallet transaction creation"""
        transaction = WalletTransaction.objects.create(
            wallet=self.wallet,
            amount=Decimal('100000'),
            transaction_type='debit',
            description='Test wallet transaction'
        )
        self.assertEqual(transaction.wallet, self.wallet)
        self.assertEqual(transaction.amount, Decimal('100000'))
