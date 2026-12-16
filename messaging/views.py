from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Q

from .models import Message, Notification
from marketplace.models import Product
from accounts.models import FarmerProfile, BuyerProfile


@login_required
def inbox(request):
    conversations = Message.objects.filter(
        Q(sender=request.user) | Q(receiver=request.user)
    )
    partners = {}
    for m in conversations.order_by('-created_at'):
        other = m.receiver if m.sender == request.user else m.sender
        if other.id not in partners:
            partners[other.id] = {
                'user': other,
                'last_message': m,
            }
    context = {'partners': list(partners.values())}
    return render(request, 'messaging/inbox.html', context)



@login_required
def conversation(request, user_id):
    other_user = get_object_or_404(User, id=user_id)
    messages_qs = Message.objects.filter(
        (Q(sender=request.user) & Q(receiver=other_user)) |
        (Q(sender=other_user) & Q(receiver=request.user))
    ).order_by('created_at')
    messages_qs.filter(receiver=request.user, is_read=False).update(is_read=True)

    product_id = request.GET.get('product')
    product = None
    if product_id:
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            product = None

    if request.method == 'POST':
        body = request.POST.get('body', '').strip()
        subject = request.POST.get('subject', 'Inquiry').strip()
        if body:
            msg = Message.objects.create(
                sender=request.user, receiver=other_user,
                product=product, subject=subject, body=body
            )
            Notification.objects.create(
                user=other_user, type='message',
                title=f'New message from {request.user.first_name or request.user.username}',
                message=body[:200],
            )
            messages.success(request, 'Message sent.')
            return redirect('messaging:conversation', user_id=user_id)
        else:
            messages.error(request, 'Message cannot be empty.')

    context = {
        'other_user': other_user,
        'messages': messages_qs,
        'product': product,
    }
    return render(request, 'messaging/conversation.html', context)


@login_required
def send_message(request, user_id):
    return redirect('messaging:conversation', user_id=user_id)