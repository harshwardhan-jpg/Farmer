import razorpay
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponseBadRequest
from django.utils import timezone

from orders.models import Order
from accounts.models import BuyerProfile
from .models import Payment

client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


@login_required
def create_razorpay_order(request):
    try:
        profile = request.user.buyer_profile
    except BuyerProfile.DoesNotExist:
        messages.error(request, 'Buyer profile not found.')
        return redirect('home')

    orders = Order.objects.filter(
        buyer=profile, payment_status='pending'
    ).exclude(status='cancelled').select_related('farmer')

    if not orders.exists():
        messages.error(request, 'No pending orders to pay.')
        return redirect('orders:buyer_orders')

    total = sum(o.total_amount for o in orders)
    amount_paise = int(total * 100)

    try:
        razorpay_order = client.order.create({
            'amount': amount_paise,
            'currency': 'INR',
            'receipt': f'order_{orders.first().id}',
            'payment_capture': '1',
        })
    except Exception as e:
        messages.error(request, f'Razorpay error: {e}')
        return redirect('orders:buyer_orders')

    for order in orders:
        Payment.objects.create(
            order=order, amount=order.total_amount,
            razorpay_order_id=razorpay_order['id'],
            status='pending', payment_method='razorpay',
        )

    context = {
        'razorpay_order_id': razorpay_order['id'],
        'razorpay_key_id': settings.RAZORPAY_KEY_ID,
        'amount': amount_paise,
        'currency': 'INR',
        'total': total,
        'orders': orders,
    }
    return render(request, 'payments/razorpay_checkout.html', context)



@csrf_exempt
@login_required
def verify_payment(request):
    if request.method != 'POST':
        return HttpResponseBadRequest('Invalid request')
    try:
        profile = request.user.buyer_profile
    except BuyerProfile.DoesNotExist:
        return HttpResponseBadRequest('Buyer profile not found')

    razorpay_payment_id = request.POST.get('razorpay_payment_id')
    razorpay_order_id = request.POST.get('razorpay_order_id')
    razorpay_signature = request.POST.get('razorpay_signature')

    try:
        client.utility.verify_payment_signature({
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature,
        })
    except Exception:
        Payment.objects.filter(razorpay_order_id=razorpay_order_id).update(status='failed')
        Order.objects.filter(
            buyer=profile, payment_status='pending'
        ).update(payment_status='failed')
        messages.error(request, 'Payment verification failed.')
        return redirect('payments:payment_failed')

    payments = Payment.objects.filter(razorpay_order_id=razorpay_order_id, status='pending')
    order_ids = list(payments.values_list('order_id', flat=True))
    payments.update(status='success', razorpay_payment_id=razorpay_payment_id,
                    razorpay_signature=razorpay_signature, paid_at=timezone.now())
    Order.objects.filter(id__in=order_ids).update(status='accepted', payment_status='paid')

    messages.success(request, 'Payment successful! Your orders are confirmed.')
    return redirect('payments:payment_success')


@login_required
def cod_payment(request, order_id):
    try:
        profile = request.user.buyer_profile
    except BuyerProfile.DoesNotExist:
        messages.error(request, 'Buyer profile not found.')
        return redirect('home')
    order = get_object_or_404(Order, id=order_id, buyer=profile)
    Payment.objects.create(
        order=order, amount=order.total_amount,
        payment_method='cod', status='success',
    )
    order.payment_status = 'cod'
    order.save()
    messages.success(request, 'Cash on Delivery order confirmed.')
    return redirect('orders:buyer_orders')


@login_required
def payment_success(request):
    return render(request, 'payments/success.html')


@login_required
def payment_failed(request):
    return render(request, 'payments/failed.html')