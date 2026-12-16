from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum

from .models import Order, OrderItem
from accounts.models import FarmerProfile, BuyerProfile


@login_required
def buyer_orders(request):
    try:
        profile = request.user.buyer_profile
    except BuyerProfile.DoesNotExist:
        messages.error(request, 'Buyer profile not found.')
        return redirect('home')
    orders = Order.objects.filter(buyer=profile).select_related('farmer').prefetch_related('items__product')
    context = {'profile': profile, 'orders': orders}
    return render(request, 'buyers/orders.html', context)


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order, pk=pk)
    user = request.user
    is_buyer = hasattr(user, 'buyer_profile') and order.buyer_id == user.buyer_profile.id
    is_farmer = hasattr(user, 'farmer_profile') and order.farmer_id == user.farmer_profile.id
    if not (is_buyer or is_farmer or user.is_staff):
        messages.error(request, 'You are not authorized to view this order.')
        return redirect('home')
    context = {'order': order}
    template = 'buyers/order_detail.html' if is_buyer else 'farmers/order_detail.html'
    return render(request, template, context)



@login_required
def farmer_orders(request):
    try:
        profile = request.user.farmer_profile
    except FarmerProfile.DoesNotExist:
        messages.error(request, 'Farmer profile not found.')
        return redirect('home')
    orders = Order.objects.filter(farmer=profile).select_related('buyer').prefetch_related('items__product')
    context = {'profile': profile, 'orders': orders}
    return render(request, 'farmers/orders.html', context)


@login_required
def accept_order(request, pk):
    try:
        profile = request.user.farmer_profile
    except FarmerProfile.DoesNotExist:
        messages.error(request, 'Only farmers can accept orders.')
        return redirect('home')
    order = get_object_or_404(Order, pk=pk, farmer=profile)
    if order.status == 'pending':
        order.status = 'accepted'
        order.save()
        messages.success(request, 'Order accepted.')
    else:
        messages.error(request, 'Only pending orders can be accepted.')
    return redirect('orders:farmer_orders')


@login_required
def reject_order(request, pk):
    try:
        profile = request.user.farmer_profile
    except FarmerProfile.DoesNotExist:
        messages.error(request, 'Only farmers can reject orders.')
        return redirect('home')
    order = get_object_or_404(Order, pk=pk, farmer=profile)
    if order.status == 'pending':
        order.status = 'cancelled'
        order.save()
        messages.success(request, 'Order rejected/cancelled.')
    else:
        messages.error(request, 'Only pending orders can be rejected.')
    return redirect('orders:farmer_orders')


@login_required
def update_order_status(request, pk):
    try:
        profile = request.user.farmer_profile
    except FarmerProfile.DoesNotExist:
        messages.error(request, 'Only farmers can update order status.')
        return redirect('home')
    order = get_object_or_404(Order, pk=pk, farmer=profile)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        valid = dict(Order.STATUS_CHOICES)
        if new_status in valid:
            order.status = new_status
            order.save()
            messages.success(request, f'Order status updated to {dict(Order.STATUS_CHOICES)[new_status]}.')
        else:
            messages.error(request, 'Invalid status.')
    return redirect('orders:farmer_orders')