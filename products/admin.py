from django.contrib import admin
from .models import Store, Category, Product, ProductImage, ProductReview, StoreReview


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ['name', 'owner', 'store_type', 'city', 'rating', 'status', 'is_featured']
    list_filter = ['store_type', 'status', 'is_featured', 'city']
    search_fields = ['name', 'owner__username', 'address', 'phone']
    readonly_fields = ['rating', 'review_count', 'created_at', 'updated_at']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'created_at']
    list_filter = ['parent']
    search_fields = ['name', 'description']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'store', 'category', 'price', 'discount_price', 'stock', 'status', 'is_featured']
    list_filter = ['status', 'is_featured', 'category', 'store']
    search_fields = ['name', 'description', 'sku', 'brand']
    readonly_fields = ['views_count', 'created_at', 'updated_at']


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ['product', 'is_primary', 'order']
    list_filter = ['is_primary']
    search_fields = ['product__name']


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'rating', 'created_at']
    list_filter = ['rating', 'created_at']
    search_fields = ['user__username', 'product__name', 'comment']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(StoreReview)
class StoreReviewAdmin(admin.ModelAdmin):
    list_display = ['store', 'user', 'rating', 'created_at']
    list_filter = ['rating', 'created_at']
    search_fields = ['user__username', 'store__name', 'comment']
    readonly_fields = ['created_at', 'updated_at']
