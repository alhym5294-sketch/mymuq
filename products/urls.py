from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('super-admin/', views.super_admin, name='super_admin'),
    path('super-admin/create-store-account/', views.create_store_account, name='create_store_account'),
    path('super-admin/create-store-for-owner/<int:owner_id>/', views.create_store_for_owner, name='create_store_for_owner'),
    path('super-admin/<int:store_id>/approve/', views.approve_store, name='approve_store'),
    path('super-admin/<int:store_id>/reject/', views.reject_store, name='reject_store'),
    path('super-admin/<int:store_id>/suspend/', views.suspend_store, name='suspend_store'),
    path('super-admin/<int:store_id>/activate/', views.activate_store, name='activate_store'),
    path('super-admin/export/', views.export_stores, name='export_stores'),
    path('super-admin/edit-owner/<int:owner_id>/', views.edit_store_owner, name='edit_store_owner'),
    path('super-admin/delete-owner/<int:owner_id>/', views.delete_store_owner, name='delete_store_owner'),
    path('owner-dashboard/', views.store_owner_dashboard, name='store_owner_dashboard'),
    path('', views.products_home, name='home'),
    path('products/', views.products_list, name='products_list'),
    path('product/<int:product_id>/', views.product_detail, name='product_detail'),
    path('stores/', views.stores_list, name='stores_list'),
    path('store/<int:store_id>/', views.store_detail, name='store_detail'),
    path('dashboard/', views.store_dashboard, name='dashboard'),
]
