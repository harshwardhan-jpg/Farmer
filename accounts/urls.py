from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/farmer/', views.farmer_register, name='farmer_register'),
    path('register/buyer/', views.buyer_register, name='buyer_register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/farmer/', views.farmer_dashboard, name='farmer_dashboard'),
    path('dashboard/buyer/', views.buyer_dashboard, name='buyer_dashboard'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
]