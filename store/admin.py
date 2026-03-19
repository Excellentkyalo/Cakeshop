# store/admin.py
from django.contrib import admin
from .models import Category, Product, Order, OrderItem, ProductImage

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'product_count']
    search_fields = ['name']
    
    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = 'Products'

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'price', 'stock_quantity', 'stock_status', 'is_available', 'is_featured']
    list_filter = ['category', 'stock_status', 'is_available', 'is_featured']
    search_fields = ['name', 'description']
    list_editable = ['stock_quantity', 'is_available', 'is_featured']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'category', 'description')
        }),
        ('Pricing & Stock', {
            'fields': ('price', 'stock_quantity', 'stock_status', 'is_available')
        }),
        ('Images', {
            'fields': ('image',)
        }),
        ('Featured', {
            'fields': ('is_featured',)
        }),
    )
    
    actions = ['mark_as_featured', 'mark_as_not_featured', 'mark_in_stock', 'mark_out_of_stock']
    
    def mark_as_featured(self, request, queryset):
        queryset.update(is_featured=True)
        self.message_user(request, f'{queryset.count()} products marked as featured')
    mark_as_featured.short_description = 'Mark selected as featured'
    
    def mark_as_not_featured(self, request, queryset):
        queryset.update(is_featured=False)
        self.message_user(request, f'{queryset.count()} products marked as not featured')
    mark_as_not_featured.short_description = 'Mark selected as not featured'
    
    def mark_in_stock(self, request, queryset):
        queryset.update(stock_quantity=10, is_available=True, stock_status='in_stock')
        self.message_user(request, f'{queryset.count()} products marked as in stock')
    mark_in_stock.short_description = 'Mark selected as in stock'
    
    def mark_out_of_stock(self, request, queryset):
        queryset.update(stock_quantity=0, is_available=False, stock_status='out_of_stock')
        self.message_user(request, f'{queryset.count()} products marked as out of stock')
    mark_out_of_stock.short_description = 'Mark selected as out of stock'

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'phone', 'total_price', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['name', 'phone', 'email']
    readonly_fields = ['created_at', 'updated_at']
    
    actions = ['mark_as_paid', 'mark_as_pending', 'mark_as_completed']
    
    def mark_as_paid(self, request, queryset):
        queryset.update(status='Paid')
        self.message_user(request, f'{queryset.count()} orders marked as paid')
    mark_as_paid.short_description = 'Mark selected as paid'
    
    def mark_as_pending(self, request, queryset):
        queryset.update(status='Pending')
        self.message_user(request, f'{queryset.count()} orders marked as pending')
    mark_as_pending.short_description = 'Mark selected as pending'
    
    def mark_as_completed(self, request, queryset):
        queryset.update(status='Completed')
        self.message_user(request, f'{queryset.count()} orders marked as completed')
    mark_as_completed.short_description = 'Mark selected as completed'

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'product', 'quantity', 'price']
    list_filter = ['order']

@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ['product', 'is_primary']
    list_filter = ['is_primary']