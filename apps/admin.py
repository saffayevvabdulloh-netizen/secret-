from django.contrib import admin
from apps.models import (
    Category, Product, ProductImage, Review, Order, OrderItem,
    SellerProfile, UserProfile, SearchHistory, PremiumPlan, PremiumPurchase,
    Wishlist, ChatRoom, ChatMessage, Notification, PromoCode
)

@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):
    list_display = ('shop_name', 'user', 'phone', 'location', 'is_verified', 'premium_plan', 'delivery_price')
    list_filter = ('is_verified', 'premium_plan')
    list_editable = ('is_verified',)
    search_fields = ('shop_name', 'user__username', 'phone')

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'icon', 'parent', 'is_top', 'order')
    list_editable = ('is_top', 'order', 'icon')

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 3

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'brand', 'price', 'old_price', 'condition', 'in_stock', 'is_featured', 'is_sale', 'is_ad', 'seller', 'sold_count', 'views_count')
    list_filter = ('condition', 'in_stock', 'is_featured', 'is_sale', 'is_ad', 'brand', 'category')
    list_editable = ('price', 'in_stock', 'is_featured', 'is_sale')
    search_fields = ('name', 'brand', 'model_name')
    inlines = [ProductImageInline]
    fieldsets = (
        ("Asosiy", {'fields': ('seller', 'category', 'name', 'brand', 'model_name', 'description', 'image', 'price', 'old_price', 'condition', 'in_stock', 'is_featured')}),
        ("Aksiya", {'fields': ('is_sale', 'sale_label', 'sale_until')}),
        ("Reklama", {'fields': ('is_ad', 'ad_until')}),
        ("Texnik", {'fields': ('storage', 'ram', 'color', 'battery', 'screen_size', 'camera', 'os', 'sim'), 'classes': ('collapse',)}),
    )

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('author', 'product', 'rating', 'created_at')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'is_status', 'payment_method', 'total_order_price', 'created_at')
    list_filter = ('is_status', 'payment_method')
    list_editable = ('is_status',)

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('product', 'order', 'count', 'price', 'item_total_price')

@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'created_at')

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'ntype', 'is_read', 'created_at')
    list_filter = ('ntype', 'is_read')
    list_editable = ('is_read',)

@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = ('code', 'discount_percent', 'max_uses', 'used_count', 'is_active', 'valid_until')
    list_editable = ('is_active',)

@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ('buyer', 'seller', 'product', 'created_at')

admin.site.register(ChatMessage)
admin.site.register(UserProfile)
admin.site.register(SearchHistory)
admin.site.register(PremiumPlan)
admin.site.register(PremiumPurchase)
admin.site.register(ProductImage)
