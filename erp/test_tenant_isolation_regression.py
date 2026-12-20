import json
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase

from .models import Client, CurrencyRate, Invoice, InvoiceItem, Product, ProductUnit, UserProfile, Warehouse


class TenantIsolationRegressionTests(TestCase):
    """High-value cross-tenant regression checks for the public business APIs."""

    def setUp(self):
        self.a = User.objects.create_user("tenant-a", password="secret123")
        self.b = User.objects.create_user("tenant-b", password="secret123")
        UserProfile.objects.create(user=self.a, role="admin")
        UserProfile.objects.create(user=self.b, role="admin")
        self.wa = Warehouse.objects.create(external_id="iso-wa", owner=self.a, name="A warehouse")
        self.wb = Warehouse.objects.create(external_id="iso-wb", owner=self.b, name="B warehouse")
        self.pa = Product.objects.create(external_id="iso-pa", owner=self.a, warehouse=self.wa, name="A product", purchase_cost_usd=5)
        self.pb = Product.objects.create(external_id="iso-pb", owner=self.b, warehouse=self.wb, name="B product", purchase_cost_usd=7)
        ProductUnit.objects.create(external_id="iso-ua", owner=self.a, product=self.pa, name="piece", price_usd=10)
        ProductUnit.objects.create(external_id="iso-ub", owner=self.b, product=self.pb, name="piece", price_usd=12)
        self.ca = Client.objects.create(external_id="iso-ca", owner=self.a, name="A client")
        self.cb = Client.objects.create(external_id="iso-cb", owner=self.b, name="B client")
        self.ia = Invoice.objects.create(external_id="iso-ia", owner=self.a, client=self.ca, total_usd=10)
        self.ib = Invoice.objects.create(external_id="iso-ib", owner=self.b, client=self.cb, total_usd=12)
        InvoiceItem.objects.create(invoice=self.ia, product=self.pa, warehouse=self.wa, total_usd=10)
        InvoiceItem.objects.create(invoice=self.ib, product=self.pb, warehouse=self.wb, total_usd=12)
        CurrencyRate.objects.create(owner=self.a, rate=Decimal("1400"), is_active=True)
        CurrencyRate.objects.create(owner=self.b, rate=Decimal("1500"), is_active=True)

    def login_as(self, user):
        self.client.force_login(user)

    def test_collections_and_details_are_tenant_bound(self):
        self.login_as(self.a)
        self.assertEqual({x["id"] for x in self.client.get("/api/products/").json()["products"]}, {"iso-pa"})
        self.assertEqual({x["id"] for x in self.client.get("/api/clients/").json()["clients"]}, {"iso-ca"})
        self.assertEqual({x["id"] for x in self.client.get("/api/invoices/?entityType=customer").json()["invoices"]}, {"iso-ia"})
        self.assertEqual(self.client.get("/api/products/iso-pb/").status_code, 404)
        self.assertEqual(self.client.get("/api/pos/products/iso-pb/").status_code, 404)

    def test_cross_tenant_mutations_are_rejected(self):
        self.login_as(self.a)
        self.assertEqual(self.client.delete("/api/invoices/iso-ib/").status_code, 404)
        response = self.client.post(
            "/api/stock/adjust/",
            data=json.dumps({"productId": "iso-pb", "unitId": "iso-ub", "quantity": 1}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.pb.stock_quantity, Decimal("0"))

    def test_tenant_exchange_rates_do_not_overwrite_each_other(self):
        self.login_as(self.a)
        self.assertEqual(self.client.get("/api/state/").json()["activeExchangeRate"], 1400.0)
        self.login_as(self.b)
        self.assertEqual(self.client.get("/api/state/").json()["activeExchangeRate"], 1500.0)

    def test_manager_cannot_read_or_write_foreign_user_payroll(self):
        foreign_staff = User.objects.create_user("foreign-staff", password="secret123")
        UserProfile.objects.create(user=foreign_staff, role="cashier", managed_by=self.b)
        self.login_as(self.a)
        self.assertEqual(self.client.get(f"/api/users/{foreign_staff.id}/payroll/").status_code, 403)
        self.assertEqual(
            self.client.post(
                f"/api/users/{foreign_staff.id}/payroll/",
                data=json.dumps({"amountIqd": "100"}),
                content_type="application/json",
            ).status_code,
            403,
        )
