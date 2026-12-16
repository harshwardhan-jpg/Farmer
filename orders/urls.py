from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('my-orders/', views.buyer_orders, name='buyer_orders'),
    path('farmer-orders/', views.farmer_orders, name='farmer_orders'),
    path('order/<int:pk>/', views.order_detail, name='order_detail'),
    path('order/<int:pk>/accept/', views.accept_order, name='accept_order'),
    path('order/<int:pk>/reject/', views.reject_order, name='reject_order'),
    path('order/<int:pk>/status/', views.update_order_status, name='update_order_status'),
]