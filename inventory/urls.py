from django.urls import path
from . import views

app_name = 'inventory'

urlpatterns = [
    path('', views.inventory_dashboard, name='dashboard'),
    path('items/', views.inventory_items_list, name='inventory_items_list'),
    path('items/add/', views.inventory_item_form, name='inventory_item_add'),
    path('items/<int:item_id>/', views.inventory_item_detail, name='inventory_item_detail'),
    path('items/<int:item_id>/edit/', views.inventory_item_form, name='inventory_item_edit'),
    path('items/<int:item_id>/movement/', views.stock_movement, name='stock_movement'),
    path('devices/', views.devices_list, name='devices_list'),
    path('devices/add/', views.device_form, name='device_add'),
    path('devices/<int:device_id>/', views.device_detail, name='device_detail'),
    path('devices/<int:device_id>/edit/', views.device_form, name='device_edit'),
    path('alerts/', views.stock_alerts_list, name='stock_alerts_list'),
    path('alerts/<int:alert_id>/', views.stock_alert_detail, name='stock_alert_detail'),
    path('alerts/<int:alert_id>/acknowledge/', views.acknowledge_alert, name='acknowledge_alert'),
    path('alerts/<int:alert_id>/resolve/', views.resolve_alert, name='resolve_alert'),
    path('purchase-requests/', views.purchase_requests_list, name='purchase_requests_list'),
    path('purchase-requests/add/', views.purchase_request_form, name='purchase_request_add'),
    path('purchase-requests/<int:request_id>/', views.purchase_request_detail, name='purchase_request_detail'),
    path('purchase-requests/<int:request_id>/review/', views.review_purchase_request, name='review_purchase_request'),
    path('purchase-requests/<int:request_id>/receive/', views.receive_purchase_request, name='receive_purchase_request'),
    path('transactions/', views.inventory_transactions_list, name='inventory_transactions_list'),
]
