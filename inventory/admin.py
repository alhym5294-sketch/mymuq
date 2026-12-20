from django.contrib import admin
from .models import InventoryItem, Device, StockAlert, PurchaseRequest, InventoryTransaction


@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'category', 'quantity', 'minimum_quantity', 'unit_price', 'status']
    list_filter = ['category', 'status']
    search_fields = ['name', 'code', 'description']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ['name', 'serial_number', 'device_type', 'brand', 'condition', 'status', 'location']
    list_filter = ['device_type', 'condition', 'status']
    search_fields = ['name', 'serial_number', 'brand', 'model']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(StockAlert)
class StockAlertAdmin(admin.ModelAdmin):
    list_display = ['item', 'alert_type', 'current_quantity', 'minimum_quantity', 'status', 'created_at']
    list_filter = ['alert_type', 'status', 'created_at']
    search_fields = ['item__name', 'message']
    readonly_fields = ['created_at', 'acknowledged_at', 'resolved_at']


@admin.register(PurchaseRequest)
class PurchaseRequestAdmin(admin.ModelAdmin):
    list_display = ['item', 'requested_quantity', 'estimated_cost', 'priority', 'status', 'created_at']
    list_filter = ['priority', 'status', 'created_at']
    search_fields = ['item__name', 'reason']
    readonly_fields = ['created_at', 'updated_at', 'approved_at']


@admin.register(InventoryTransaction)
class InventoryTransactionAdmin(admin.ModelAdmin):
    list_display = ['item', 'transaction_type', 'quantity', 'previous_quantity', 'new_quantity', 'created_at']
    list_filter = ['transaction_type', 'created_at']
    search_fields = ['item__name', 'reason']
    readonly_fields = ['created_at']
