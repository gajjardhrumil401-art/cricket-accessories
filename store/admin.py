from django.contrib import admin
from .models import Category, Product, ProductImage, Order, OrderItem, Review, Payment, WishlistItem, ReturnRequest


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 2


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'price', 'stock', 'available', 'featured', 'created']
    list_filter = ['available', 'featured', 'created', 'updated', 'category']
    list_editable = ['price', 'stock', 'available', 'featured']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name', 'description']
    inlines = [ProductImageInline]
    ordering = ['name']


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    raw_id_fields = ['product']
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'full_name', 'email', 'phone', 'total_amount', 'status', 'created']
    list_filter = ['status', 'created']
    search_fields = ['full_name', 'email', 'phone']
    inlines = [OrderItemInline]
    readonly_fields = ['created', 'updated']


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['order', 'payment_method', 'amount', 'status', 'transaction_id', 'created']
    list_filter = ['payment_method', 'status', 'created']
    search_fields = ['transaction_id', 'order__id']
    readonly_fields = ['created']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'rating', 'created', 'active']
    list_filter = ['rating', 'active', 'created']
    search_fields = ['product__name', 'user__username']
    list_editable = ['active']


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ['user', 'product', 'created']
    search_fields = ['user__username', 'product__name']


@admin.register(ReturnRequest)
class ReturnRequestAdmin(admin.ModelAdmin):
    list_display = ['order', 'user', 'request_type', 'status', 'created']
    list_filter = ['request_type', 'status', 'created']
    list_editable = ['status']
    search_fields = ['order__id', 'user__username', 'reason']
