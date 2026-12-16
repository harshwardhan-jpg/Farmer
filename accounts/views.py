from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Sum, Count
from django.utils import timezone

from .models import FarmerProfile, BuyerProfile
from marketplace.models import Product
from orders.models import Order as OrderModel


def home(request):
    categories = None
    featured = None
    try:
        from marketplace.models import ProductCategory, Product
        categories = ProductCategory.objects.filter(is_active=True)[:8]
        featured = Product.objects.filter(is_available=True, is_approved=True).order_by('-created_at')[:8]
    except Exception:
        pass
    context = {
        'categories': categories,
        'featured': featured,
    }
    return render(request, 'home.html', context)


def about(request):
    return render(request, 'about.html')


def contact(request):
    if request.method == 'POST':
        messages.success(request, 'Thank you for contacting us. We will get back to you soon!')
        return redirect('contact')
    return render(request, 'contact.html')


def _register(request, role):
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        mobile = request.POST.get('mobile', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        password2 = request.POST.get('password2', '')

        if not all([full_name, mobile, email, password]):
            messages.error(request, 'All fields are required.')
            return redirect(request.path)

        if password != password2:
            messages.error(request, 'Passwords do not match.')
            return redirect(request.path)

        if len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters.')
            return redirect(request.path)

        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, 'Enter a valid email address.')
            return redirect(request.path)

        if User.objects.filter(username=email).exists():
            messages.error(request, 'A user with this email already exists.')
            return redirect(request.path)

        user = User.objects.create_user(username=email, email=email, password=password)
        user.first_name = full_name
        user.save()

        if role == 'farmer':
            village = request.POST.get('village', '').strip()
            district = request.POST.get('district', '').strip()
            state = request.POST.get('state', '').strip()
            farm_details = request.POST.get('farm_details', '').strip()
            profile_photo = request.FILES.get('profile_photo')
            FarmerProfile.objects.create(
                user=user, full_name=full_name, mobile=mobile, email=email,
                village=village, district=district, state=state,
                farm_details=farm_details, profile_photo=profile_photo
            )
            messages.success(request, 'Farmer account created successfully! You can now log in.')
        else:
            delivery_address = request.POST.get('delivery_address', '').strip()
            city = request.POST.get('city', '').strip()
            state = request.POST.get('state', '').strip()
            pincode = request.POST.get('pincode', '').strip()
            BuyerProfile.objects.create(
                user=user, full_name=full_name, mobile=mobile, email=email,
                delivery_address=delivery_address, city=city, state=state, pincode=pincode
            )
            messages.success(request, 'Buyer account created successfully! You can now log in.')

        return redirect('accounts:login')

    return render(request, f'register_{role}.html', {'role': role})


def farmer_register(request):
    return _register(request, 'farmer')


def buyer_register(request):
    return _register(request, 'buyer')


def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=email, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            if user.is_staff or user.is_superuser:
                return redirect('admin_dashboard')
            try:
                if hasattr(user, 'farmer_profile'):
                    return redirect('accounts:farmer_dashboard')
            except Exception:
                pass
            try:
                if hasattr(user, 'buyer_profile'):
                    return redirect('accounts:buyer_dashboard')
            except Exception:
                pass
            return redirect('home')
        messages.error(request, 'Invalid email or password.')
    return render(request, 'login.html')


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')


@login_required
def farmer_dashboard(request):
    try:
        profile = request.user.farmer_profile
    except FarmerProfile.DoesNotExist:
        messages.error(request, 'Farmer profile not found.')
        return redirect('home')

    products = Product.objects.filter(farmer=profile)
    total_products = products.count()
    total_orders = OrderModel.objects.filter(farmer=profile).count()
    pending_orders = OrderModel.objects.filter(farmer=profile, status='pending').count()
    total_sales = OrderModel.objects.filter(farmer=profile, status='delivered').aggregate(
        total=Sum('total_amount'))['total'] or 0
    recent_orders = OrderModel.objects.filter(farmer=profile).order_by('-created_at')[:5]

    context = {
        'profile': profile,
        'total_products': total_products,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'total_sales': total_sales,
        'recent_orders': recent_orders,
        'products': products,
    }
    return render(request, 'farmers/dashboard.html', context)


@login_required
def buyer_dashboard(request):
    try:
        profile = request.user.buyer_profile
    except BuyerProfile.DoesNotExist:
        messages.error(request, 'Buyer profile not found.')
        return redirect('home')

    orders = OrderModel.objects.filter(buyer=profile).order_by('-created_at')[:5]
    context = {
        'profile': profile,
        'orders': orders,
    }
    return render(request, 'buyers/dashboard.html', context)


@login_required
def edit_profile(request):
    user = request.user
    try:
        profile = user.farmer_profile
        is_farmer = True
    except FarmerProfile.DoesNotExist:
        profile = user.buyer_profile
        is_farmer = False

    if request.method == 'POST':
        user.first_name = request.POST.get('full_name', user.first_name)
        user.save()
        profile.full_name = request.POST.get('full_name', profile.full_name)
        profile.mobile = request.POST.get('mobile', profile.mobile)
        profile.email = request.POST.get('email', profile.email)
        if is_farmer:
            profile.village = request.POST.get('village', profile.village)
            profile.district = request.POST.get('district', profile.district)
            profile.state = request.POST.get('state', profile.state)
            profile.farm_details = request.POST.get('farm_details', profile.farm_details)
        else:
            profile.delivery_address = request.POST.get('delivery_address', profile.delivery_address)
            profile.city = request.POST.get('city', profile.city)
            profile.state = request.POST.get('state', profile.state)
            profile.pincode = request.POST.get('pincode', profile.pincode)
        if request.FILES.get('profile_photo'):
            profile.profile_photo = request.FILES.get('profile_photo')
        profile.save()
        messages.success(request, 'Profile updated successfully!')
        return redirect('accounts:edit_profile')

    context = {'profile': profile, 'is_farmer': is_farmer}
    return render(request, 'accounts/edit_profile.html', context)



@login_required
def admin_dashboard(request):
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, 'Admin access only.')
        return redirect('home')
    from marketplace.models import Product
    from orders.models import Order
    from payments.models import Payment
    total_farmers = FarmerProfile.objects.count()
    total_buyers = BuyerProfile.objects.count()
    total_products = Product.objects.count()
    total_orders = Order.objects.count()
    completed_orders = Order.objects.filter(status='delivered').count()
    pending_orders = Order.objects.filter(status='pending').count()
    total_value = Payment.objects.filter(status='success').aggregate(
        total=Sum('amount'))['total'] or 0
    recent_orders = Order.objects.select_related('buyer', 'farmer').order_by('-created_at')[:10]
    context = {
        'total_farmers': total_farmers,
        'total_buyers': total_buyers,
        'total_products': total_products,
        'total_orders': total_orders,
        'completed_orders': completed_orders,
        'pending_orders': pending_orders,
        'total_value': total_value,
        'recent_orders': recent_orders,
    }
    return render(request, 'admin_dashboard/dashboard.html', context)