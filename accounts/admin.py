from django.contrib import admin
from .models import FarmerProfile, BuyerProfile


@admin.register(FarmerProfile)
class FarmerProfileAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'user', 'mobile', 'village', 'district', 'state', 'is_verified', 'created_at']
    list_filter = ['is_verified', 'state', 'district']
    search_fields = ['full_name', 'mobile', 'user__email', 'village']
    list_editable = ['is_verified']


@admin.register(BuyerProfile)
class BuyerProfileAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'user', 'mobile', 'city', 'state', 'pincode', 'created_at']
    list_filter = ['state', 'city']
    search_fields = ['full_name', 'mobile', 'user__email']
