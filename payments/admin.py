from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['order', 'amount', 'status', 'payment_method', 'razorpay_payment_id', 'created_at']
    list_filter = ['status', 'payment_method']
    search_fields = ['razorpay_payment_id', 'razorpay_order_id', 'order__order_number']
