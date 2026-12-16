from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.core.paginator import Paginator

from .models import ProductCategory, Product, ProductImage, Review, Cart, CartItem
from accounts.models import FarmerProfile, BuyerProfile
from orders.models import Order, OrderItem


def product_list(request):
    products = Product.objects.filter(is_available=True, is_approved=True).select_related('farmer', 'category')
    categories = ProductCategory.objects.filter(is_active=True)

    q = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()
    location = request.GET.get('location', '').strip()
    sort = request.GET.get('sort', '-created_at')

    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if category:
        products = products.filter(category__slug=category)
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)
    if location:
        products = filters_by_location(products, location)

    if sort == 'price_low':
        products = products.order_by('price')
    elif sort == 'price_high':
        products = products.order_by('-price')
    elif sort == 'name':
        products = products.order_by('name')
    else:
        products = products.order_by('-created_at')

    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'products': page_obj,
        'categories': categories,
        'page_obj': page_obj,
        'q': q,
        'category': category,
        'min_price': min_price,
        'max_price': max_price,
        'location': location,
        'sort': sort,
    }
    return render(request, 'marketplace/product_list.html', context)


def filters_by_location(products, location):
    terms = [t.strip() for t in location.split(',') if t.strip()]
    for term in terms:
        products = products.filter(location__icontains=term)
    return products


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_available=True, is_approved=True)
    images = product.images.all()
    reviews = product.reviews.select_related('buyer__user').all()[:10]
    user_review = None
    if request.user.is_authenticated:
        try:
            buyer = request.user.buyer_profile
            user_review = Review.objects.filter(product=product, buyer=buyer).first()
        except Exception:
            pass
    context = {
        'product': product,
        'images': images,
        'reviews': reviews,
        'user_review': user_review,
    }
    return render(request, 'marketplace/product_detail.html', context)


def category_products(request, slug):
    category = get_object_or_404(ProductCategory, slug=slug, is_active=True)
    products = Product.objects.filter(category=category, is_available=True, is_approved=True)
    context = {
        'category': category,
        'products': products,
    }
    return render(request, 'marketplace/category_products.html', context)



# ---------- Farmer Product Management ----------

@login_required
def farmer_product_list(request):
    try:
        profile = request.user.farmer_profile
    except FarmerProfile.DoesNotExist:
        messages.error(request, 'Only farmers can access this page.')
        return redirect('home')
    products = Product.objects.filter(farmer=profile)
    context = {'profile': profile, 'products': products}
    return render(request, 'farmers/product_list.html', context)


@login_required
def farmer_add_product(request):
    try:
        profile = request.user.farmer_profile
    except FarmerProfile.DoesNotExist:
        messages.error(request, 'Only farmers can add products.')
        return redirect('home')

    categories = ProductCategory.objects.filter(is_active=True)
    if request.method == 'POST':
        category_id = request.POST.get('category')
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        price = request.POST.get('price')
        quantity = request.POST.get('quantity')
        unit = request.POST.get('unit', 'kg')
        location = request.POST.get('location', '').strip()
        is_available = request.POST.get('is_available') == 'on'
        image = request.FILES.get('image')

        if not all([category_id, name, price, quantity]):
            messages.error(request, 'Category, product name, price and quantity are required.')
        else:
            try:
                category = ProductCategory.objects.get(id=category_id)
            except ProductCategory.DoesNotExist:
                category = None
                messages.error(request, 'Invalid category.')

            from django.utils.text import slugify
            base_slug = slugify(name)
            slug = base_slug
            counter = 1
            while Product.objects.filter(farmer=profile, slug=slug).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1

            product = Product.objects.create(
                farmer=profile, category=category, name=name, slug=slug,
                description=description, price=price, quantity=quantity,
                unit=unit, location=location or profile.location,
                is_available=is_available, is_approved=False
            )
            if image:
                ProductImage.objects.create(product=product, image=image)
            messages.success(request, 'Product added! It will appear after admin approval.')
            return redirect('marketplace:farmer_product_list')


@login_required
def farmer_edit_product(request, pk):
    try:
        profile = request.user.farmer_profile
    except FarmerProfile.DoesNotExist:
        messages.error(request, 'Only farmers can edit products.')
        return redirect('home')
    product = get_object_or_404(Product, pk=pk, farmer=profile)
    categories = ProductCategory.objects.filter(is_active=True)

    if request.method == 'POST':
        category_id = request.POST.get('category')
        product.name = request.POST.get('name', product.name)
        product.description = request.POST.get('description', product.description)
        product.price = request.POST.get('price', product.price)
        product.quantity = request.POST.get('quantity', product.quantity)
        product.unit = request.POST.get('unit', product.unit)
        product.location = request.POST.get('location', product.location)
        product.is_available = request.POST.get('is_available') == 'on'
        try:
            product.category = ProductCategory.objects.get(id=category_id)
        except ProductCategory.DoesNotExist:
            pass
        from django.utils.text import slugify
        product.slug = slugify(product.name)
        product.save()
        if request.FILES.get('image'):
            ProductImage.objects.create(product=product, image=request.FILES.get('image'))
        messages.success(request, 'Product updated!')
        return redirect('marketplace:farmer_product_list')

    context = {'profile': profile, 'product': product, 'categories': categories,
               'unit_choices': Product.UNIT_CHOICES}
    return render(request, 'farmers/edit_product.html', context)


@login_required
def farmer_delete_product(request, pk):
    try:
        profile = request.user.farmer_profile
    except FarmerProfile.DoesNotExist:
        messages.error(request, 'Only farmers can delete products.')
        return redirect('home')
    product = get_object_or_404(Product, pk=pk, farmer=profile)
    if request.method == 'POST':
        product.delete()
        messages.success(request, 'Product deleted.')
        return redirect('marketplace:farmer_product_list')
    context = {'profile': profile, 'product': product}
    return render(request, 'farmers/delete_product.html', context)



# ---------- Cart ----------

@login_required
def cart_view(request):
    try:
        profile = request.user.buyer_profile
    except BuyerProfile.DoesNotExist:
        messages.error(request, 'Only buyers have a cart.')
        return redirect('home')
    cart, _ = Cart.objects.get_or_create(buyer=profile)
    context = {'profile': profile, 'cart': cart}
    return render(request, 'marketplace/cart.html', context)


@login_required
def cart_add(request, pk):
    try:
        profile = request.user.buyer_profile
    except BuyerProfile.DoesNotExist:
        messages.error(request, 'Only buyers can add to cart.')
        return redirect('home')
    product = get_object_or_404(Product, pk=pk, is_available=True, is_approved=True)
    cart, _ = Cart.objects.get_or_create(buyer=profile)
    item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    if not created:
        item.quantity += int(request.POST.get('quantity', 1))
    item.save()
    messages.success(request, f'{product.name} added to cart.')
    return redirect('marketplace:cart')


@login_required
def cart_update(request, item_id):
    try:
        profile = request.user.buyer_profile
    except BuyerProfile.DoesNotExist:
        return redirect('home')
    item = get_object_or_404(CartItem, id=item_id, cart__buyer=profile)
    if request.method == 'POST':
        qty = int(request.POST.get('quantity', 1))
        if qty < 1:
            item.delete()
        else:
            item.quantity = qty
            item.save()
    return redirect('marketplace:cart')


@login_required
def cart_remove(request, item_id):
    try:
        profile = request.user.buyer_profile
    except BuyerProfile.DoesNotExist:
        return redirect('home')
    item = get_object_or_404(CartItem, id=item_id, cart__buyer=profile)
    item.delete()
    messages.info(request, 'Item removed from cart.')
    return redirect('marketplace:cart')


# ---------- Checkout ----------

@login_required
def checkout(request):
    try:
        profile = request.user.buyer_profile
    except BuyerProfile.DoesNotExist:
        messages.error(request, 'Only buyers can checkout.')
        return redirect('home')
    cart, _ = Cart.objects.get_or_create(buyer=profile)
    items = cart.items.select_related('product')
    if not items:
        messages.error(request, 'Your cart is empty.')
        return redirect('marketplace:cart')

    from orders.models import Address
    addresses = profile.addresses.all()

    if request.method == 'POST':
        address_id = request.POST.get('address')
        payment_method = request.POST.get('payment_method')
        notes = request.POST.get('notes', '').strip()

        try:
            address = Address.objects.get(id=address_id, buyer=profile)
        except Exception:
            address = None

        if not address:
            messages.error(request, 'Please select a valid delivery address.')
            return redirect('marketplace:checkout')

        orders_created = []
        for farmer_id, farmer_items in _group_by_farmer(items):
            farmer = FarmerProfile.objects.get(id=farmer_id)
            total = sum(i.subtotal for i in farmer_items)
            order = Order.objects.create(
                buyer=profile, farmer=farmer, total_amount=total,
                delivery_address=str(address),
                notes=notes,
                payment_status='paid' if payment_method == 'cod' else 'pending',
            )
            for i in farmer_items:
                OrderItem.objects.create(
                    order=order, product=i.product, quantity=i.quantity,
                    price=i.product.price
                )
            orders_created.append(order)

        cart.items.all().delete()

        if payment_method == 'cod':
            from payments.models import Payment
            for order in orders_created:
                Payment.objects.create(
                    order=order, amount=order.total_amount,
                    payment_method='cod', status='success',
                )
            messages.success(request, 'Order placed! Cash on Delivery.')
            return redirect('orders:buyer_orders')
        else:
            return redirect('payments:create_razorpay_order')

    context = {
        'profile': profile, 'cart': cart, 'items': items,
        'total': cart.total, 'addresses': addresses,
    }
    return render(request, 'marketplace/checkout.html', context)


def _group_by_farmer(items):
    from itertools import groupby
    sorted_items = sorted(items, key=lambda i: i.product.farmer.id)
    result = []
    for fid, group in groupby(sorted_items, key=lambda i: i.product.farmer.id):
        result.append((fid, list(group)))
    return result


# ---------- Review ----------

@login_required
def add_review(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    try:
        profile = request.user.buyer_profile
    except BuyerProfile.DoesNotExist:
        messages.error(request, 'Only buyers can review.')
        return redirect('marketplace:product_detail', slug=product.slug)
    if request.method == 'POST':
        rating = int(request.POST.get('rating', 5))
        comment = request.POST.get('comment', '').strip()
        Review.objects.update_or_create(
            product=product, buyer=profile,
            defaults={'rating': rating, 'comment': comment}
        )
        messages.success(request, 'Review submitted!')
    return redirect('marketplace:product_detail', slug=product.slug)