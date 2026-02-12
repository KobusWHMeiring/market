from django.contrib import admin
from django import forms
from django.db import transaction
from django.utils.html import format_html
from django.urls import path
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import (
    Category, Product, ProductImage, Variant, 
    DeliveryZone, StockAdjustment, Order, OrderLine, OpsSettings
)


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ['image', 'alt_text', 'is_primary', 'sort_order']


class VariantInline(admin.TabularInline):
    model = Variant
    extra = 1
    fields = ['name', 'sku', 'price', 'stock_consumption', 'is_weight_based', 'is_active']


class StockAdjustmentInline(admin.TabularInline):
    model = StockAdjustment
    extra = 0
    fields = ['quantity_change', 'reason', 'notes', 'created_by', 'created_at']
    readonly_fields = ['created_by', 'created_at']
    can_delete = False
    
    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'sort_order', 'is_active']
    list_editable = ['sort_order', 'is_active']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'category', 'unit_type', 'stock_display', 
        'reserved_display', 'available_display', 'is_active'
    ]
    list_filter = ['category', 'unit_type', 'is_active']
    list_editable = ['is_active']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    inlines = [VariantInline, ProductImageInline, StockAdjustmentInline]
    
    def stock_display(self, obj):
        return f"{obj.stock_quantity} {obj.unit_type}"
    stock_display.short_description = 'Stock'
    
    def reserved_display(self, obj):
        return f"{obj.reserved_quantity} {obj.unit_type}"
    reserved_display.short_description = 'Reserved'
    
    def available_display(self, obj):
        color = 'green' if obj.available_stock > 0 else 'red'
        return format_html(
            '<span style="color: {};">{} {}</span>',
            color,
            obj.available_stock,
            obj.unit_type
        )
    available_display.short_description = 'Available'


@admin.register(Variant)
class VariantAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'product', 'sku', 'price', 'stock_consumption', 
        'is_weight_based', 'is_in_stock', 'is_active'
    ]
    list_filter = ['product', 'is_weight_based', 'is_active']
    search_fields = ['name', 'sku', 'product__name']
    list_editable = ['price', 'is_active']


@admin.register(DeliveryZone)
class DeliveryZoneAdmin(admin.ModelAdmin):
    list_display = ['name', 'base_fee', 'is_active', 'postcodes_display']
    list_editable = ['base_fee', 'is_active']
    search_fields = ['name', 'postcodes']
    
    def postcodes_display(self, obj):
        postcodes = obj.get_postcode_list()
        if len(postcodes) > 5:
            return f"{', '.join(postcodes[:5])}... ({len(postcodes)} total)"
        return ', '.join(postcodes)
    postcodes_display.short_description = 'Postcodes'


@admin.register(StockAdjustment)
class StockAdjustmentAdmin(admin.ModelAdmin):
    list_display = [
        'product', 'quantity_change', 'reason', 'created_by', 'created_at'
    ]
    list_filter = ['reason', 'created_at']
    search_fields = ['product__name', 'notes']
    date_hierarchy = 'created_at'
    readonly_fields = ['created_by', 'created_at']
    
    def save_model(self, request, obj, form, change):
        if not change:  # New adjustment
            obj.created_by = request.user
            # Update product stock
            product = obj.product
            product.stock_quantity += obj.quantity_change
            product.save()
        super().save_model(request, obj, form, change)


class OrderLineInline(admin.TabularInline):
    model = OrderLine
    extra = 0
    readonly_fields = [
        'variant', 'product_name', 'variant_name',
        'quantity', 'unit_price', 'line_total', 'stock_consumed', 'weight_sold'
    ]
    can_delete = False
    fields = [
        'product_name', 'variant_name', 'quantity',
        'unit_price', 'line_total', 'stock_consumed', 'weight_sold'
    ]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'customer_name', 'status', 'source', 'fulfillment_method',
        'delivery_zone', 'total', 'created_at'
    ]
    list_filter = ['status', 'fulfillment_method', 'created_at']
    search_fields = ['customer_name', 'customer_email', 'id']
    readonly_fields = ['created_at', 'updated_at', 'subtotal', 'delivery_fee', 'total']
    date_hierarchy = 'created_at'
    inlines = [OrderLineInline]
    actions = [
        'mark_confirmed', 'mark_paid', 'mark_packed',
        'mark_shipped', 'mark_completed', 'mark_cancelled'
    ]
    fieldsets = (
        ('Order Information', {
            'fields': ('status', 'source', 'fulfillment_method', 'delivery_zone')
        }),
        ('Customer Information', {
            'fields': ('customer_name', 'customer_email', 'customer_phone', 'user')
        }),
        ('Financial', {
            'fields': ('subtotal', 'delivery_fee', 'total')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def mark_confirmed(self, request, queryset):
        updated = queryset.update(status='confirmed')
        self.message_user(request, f"{updated} order(s) marked as confirmed")
    mark_confirmed.short_description = 'Mark selected orders as confirmed'

    def mark_paid(self, request, queryset):
        updated = queryset.update(status='paid')
        self.message_user(request, f"{updated} order(s) marked as paid")
    mark_paid.short_description = 'Mark selected orders as paid'

    def mark_packed(self, request, queryset):
        updated = queryset.update(status='packed')
        self.message_user(request, f"{updated} order(s) marked as packed")
    mark_packed.short_description = 'Mark selected orders as packed'

    def mark_shipped(self, request, queryset):
        updated = queryset.update(status='shipped')
        self.message_user(request, f"{updated} order(s) marked as shipped")
    mark_shipped.short_description = 'Mark selected orders as shipped'

    def mark_completed(self, request, queryset):
        updated = queryset.update(status='completed')
        self.message_user(request, f"{updated} order(s) marked as completed")
    mark_completed.short_description = 'Mark selected orders as completed'

    def mark_cancelled(self, request, queryset):
        updated = queryset.update(status='cancelled')
        self.message_user(request, f"{updated} order(s) marked as cancelled")
    mark_cancelled.short_description = 'Mark selected orders as cancelled'


# Custom Harvest Mode Admin View
class HarvestForm(forms.Form):
    """Form for quick stock addition"""
    product = forms.ModelChoiceField(
        queryset=Product.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'vLargeTextField'})
    )
    quantity = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=0.01,
        widget=forms.NumberInput(attrs={'class': 'vIntegerField'})
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 2, 'cols': 40})
    )


class HarvestAdminSite(admin.AdminSite):
    """Custom admin site with Harvest Mode"""
    
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('harvest/', self.admin_view(self.harvest_view), name='harvest'),
        ]
        return custom_urls + urls
    
    def harvest_view(self, request):
        """Harvest Mode - Quick stock addition interface"""
        if request.method == 'POST':
            form = HarvestForm(request.POST)
            if form.is_valid():
                with transaction.atomic():
                    product = form.cleaned_data['product']
                    quantity = form.cleaned_data['quantity']
                    notes = form.cleaned_data['notes']
                    
                    # Create stock adjustment
                    StockAdjustment.objects.create(
                        product=product,
                        quantity_change=quantity,
                        reason='harvest',
                        notes=notes or f'Added via Harvest Mode',
                        created_by=request.user
                    )
                    
                    # Update product stock
                    product.stock_quantity += quantity
                    product.save()
                    
                    messages.success(
                        request,
                        f'Successfully added {quantity} {product.unit_type} to {product.name}'
                    )
                    return redirect('harvestadmin:harvest')
        else:
            form = HarvestForm()
        
        # Get recent harvests
        recent_harvests = StockAdjustment.objects.filter(
            reason='harvest'
        ).select_related('product').order_by('-created_at')[:10]
        
        context = {
            'form': form,
            'recent_harvests': recent_harvests,
            'title': 'Harvest Mode',
            **self.each_context(request),
        }
        return render(request, 'admin/harvest.html', context)


# Create custom admin instance
admin_site = HarvestAdminSite(name='harvestadmin')

# Register all models with custom admin
admin_site.register(Category, CategoryAdmin)
admin_site.register(Product, ProductAdmin)
admin_site.register(Variant, VariantAdmin)
admin_site.register(DeliveryZone, DeliveryZoneAdmin)
admin_site.register(StockAdjustment, StockAdjustmentAdmin)
admin_site.register(Order, OrderAdmin)


@admin.register(OpsSettings)
class OpsSettingsAdmin(admin.ModelAdmin):
    list_display = ['is_market_open', 'delivery_active', 'next_delivery_date']

    def has_add_permission(self, request):
        return not OpsSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


admin_site.register(OpsSettings, OpsSettingsAdmin)
