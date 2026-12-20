from decimal import Decimal
from django.test import TestCase
from django.contrib.auth.models import User
from .models import Invoice, InvoiceItem, Product, Warehouse, ReturnDocument, ReturnItem, Client, Purchase, PurchaseItem, Supplier, CashVoucher, AccountMovement
from .services import _create_sale_return, _create_purchase_return, FinanceServiceError
from .analytics import LedgerAnalyticsService, dashboard_analytics_payload
from django.utils import timezone

class ReturnLogicTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="password")
        self.warehouse = Warehouse.objects.create(external_id="wh", owner=self.owner, name="Warehouse")
        self.product = Product.objects.create(
            external_id="prod", owner=self.owner, warehouse=self.warehouse,
            name="Product", stock_quantity=Decimal("10"), purchase_cost_usd=Decimal("10"),
        )
        self.client = Client.objects.create(external_id="client", owner=self.owner, name="Client")
        self.invoice = Invoice.objects.create(
            external_id="inv1", owner=self.owner, client=self.client,
            total_usd=Decimal("100"), subtotal_usd=Decimal("100"),
        )
        InvoiceItem.objects.create(
            invoice=self.invoice, product=self.product, warehouse=self.warehouse,
            quantity=Decimal("1"), total_usd=Decimal("100"), total_cost_usd=Decimal("10"), cost_status="ok",
            qty_in_base=Decimal("1"),
            cost_breakdown=[{"quantity": 1, "costUsd": 10, "unitCostUsd": 10}],
        )

    def test_sale_return_reduces_net_profit(self):
        analytics = LedgerAnalyticsService(since=timezone.now() - timezone.timedelta(days=1))
        initial_profit = analytics.net_profit()
        self.assertEqual(initial_profit, Decimal("90.0000"))

        payload = {
            "invoiceId": "inv1",
            "items": [{"productId": "prod", "qty": 1}],
            "createdAt": timezone.now().isoformat(),
        }
        _create_sale_return(payload, owner=self.owner)

        final_profit = analytics.net_profit()
        self.assertEqual(final_profit, Decimal("0.0000"))

    def test_purchase_return_does_not_affect_net_profit(self):
        supplier = Supplier.objects.create(external_id="supp", owner=self.owner, name="Supplier")
        purchase = Purchase.objects.create(
            external_id="pur1", owner=self.owner, supplier=supplier,
            cost_usd=Decimal("50"),
        )
        PurchaseItem.objects.create(
            purchase=purchase, product=self.product, warehouse=self.warehouse,
            quantity=Decimal("1"), total_usd=Decimal("50"), 
        )
        
        analytics = LedgerAnalyticsService(since=timezone.now() - timezone.timedelta(days=1))
        initial_profit = analytics.net_profit()
        
        payload = {
            "purchaseId": "pur1",
            "items": [{"productId": "prod", "qty": 1}],
            "createdAt": timezone.now().isoformat(),
        }
        _create_purchase_return(payload, owner=self.owner)
        
        final_profit = analytics.net_profit()
        self.assertEqual(initial_profit, final_profit)

    def test_partial_sale_return(self):
        analytics = LedgerAnalyticsService(since=timezone.now() - timezone.timedelta(days=1))
        initial_profit = analytics.net_profit()
        self.assertEqual(initial_profit, Decimal("90.0000"))

        item = InvoiceItem.objects.get(invoice__external_id="inv1")
        item.quantity = Decimal("1")
        item.qty_in_base = Decimal("1")
        item.save()
        
        payload = {
            "invoiceId": "inv1",
            "items": [{"productId": "prod", "qty": 0.5}],
            "createdAt": timezone.now().isoformat(),
        }
        _create_sale_return(payload, owner=self.owner)

        final_profit = analytics.net_profit()
        self.assertEqual(final_profit, Decimal("45.0000"))

    def test_processing_same_return_twice_fails(self):
        payload = {
            "invoiceId": "inv1",
            "items": [{"productId": "prod", "qty": 1}],
            "createdAt": timezone.now().isoformat(),
        }
        _create_sale_return(payload, owner=self.owner)
        
        with self.assertRaises(FinanceServiceError) as cm:
            _create_sale_return(payload, owner=self.owner)
        # Reason can be RETURN_EXISTS or RETURN_QTY_EXCEEDS_AVAILABLE
        self.assertIn(cm.exception.reason, ["RETURN_EXISTS", "RETURN_QTY_EXCEEDS_AVAILABLE"])

    def test_tenant_smart_report_uses_persisted_vouchers_and_return_account_movement(self):
        created = _create_sale_return({
            "invoiceId": "inv1",
            "items": [{"productId": "prod", "qty": 1}],
            "createdAt": timezone.now().isoformat(),
        }, owner=self.owner)
        CashVoucher.objects.create(
            owner=self.owner,
            external_id="CV-EXPENSE",
            voucher_type="payment",
            category="rent",
            amount_usd=Decimal("5"),
        )
        CashVoucher.objects.create(
            owner=self.owner,
            external_id="CV-RECEIPT",
            voucher_type="receipt",
            category="commission",
            amount_usd=Decimal("2"),
        )

        payload = dashboard_analytics_payload(owner=self.owner)

        self.assertEqual(payload["reports"]["sales"]["netSalesUsd"], 0.0)
        self.assertEqual(payload["reports"]["sales"]["netProfitUsd"], -3.0)
        movement = AccountMovement.objects.get(reference_id=created.external_id)
        self.assertEqual(movement.movement_type, "return")
        self.assertEqual(movement.credit_usd, Decimal("100"))
