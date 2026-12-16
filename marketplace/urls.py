from django.urls import path
from . import views

app_name = 'marketplace'

urlpatterns = [
    path('products/', views.product_list, name='product_list'),
    path('products/<slug:slug>/', views.product_detail, name='product_detail'),
    path('category/<slug:slug>/', views.category_products, name='category_products'),
    path('farmer/products/', views.farmer_product_list, name='farmer_product_list'),
    path('farmer/products/add/', views.farmer_add_product, name='farmer_add_product'),
    path('farmer/products/<int:pk>/edit/', views.farmer_edit_product, name='farmer_edit_product'),
    path('farmer/products/<int:pk>/delete/', views.farmer_delete_product, name='farmer_delete_product'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:pk>/', views.cart_add, name='cart_add'),
    path('cart/update/<int:item_id>/', views.cart_update, name='cart_update'),
    path('cart/remove/<int:item_id>/', views.cart_remove, name='cart_remove'),
    path('checkout/', views.checkout, name='checkout'),
    path('review/add/<int:product_id>/', views.add_review, name='add_review'),
]