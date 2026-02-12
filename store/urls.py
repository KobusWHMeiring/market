from django.urls import path
from . import views

app_name = 'store'

urlpatterns = [
    # Storefront
    path('', views.home, name='home'),
    path('products/', views.product_list, name='product_list'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('category/<slug:slug>/', views.category_products, name='category'),
    
    # Cart
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/', views.cart_add, name='cart_add'),
    path('cart/update/<int:variant_id>/', views.cart_update, name='cart_update'),
    path('cart/remove/<int:variant_id>/', views.cart_remove, name='cart_remove'),
    path('cart/count/', views.cart_count, name='cart_count'),

    # Checkout
    path('checkout/', views.checkout, name='checkout'),
    path('order/confirmation/<int:order_id>/', views.order_confirmation, name='order_confirmation'),

    # Staff POS
    path('staff/pos/', views.pos, name='pos'),
    path('staff/pos/sell/<int:variant_id>/', views.pos_sell, name='pos_sell'),
    path('staff/pos/weight/<int:variant_id>/', views.pos_weight_sell, name='pos_weight_sell'),
]
