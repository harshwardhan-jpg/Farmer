from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator


class FarmerProfile(models.Model):
    """Profile for a farmer who sells agricultural products directly."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='farmer_profile')
    full_name = models.CharField(max_length=100)
    mobile = models.CharField(max_length=15, validators=[
        RegexValidator(r'^\+?\d{10,15}$', 'Enter a valid mobile number.')
    ])
    email = models.EmailField(blank=True)
    village = models.CharField(max_length=100)
    district = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    farm_details = models.TextField(blank=True, help_text='Describe your farm, crops and experience.')
    profile_photo = models.ImageField(upload_to='farmers/profiles/', blank=True, null=True)
    is_verified = models.BooleanField(default=False, help_text='Admin verified farmer badge.')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Farmer Profile'
        verbose_name_plural = 'Farmer Profiles'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.full_name} (Farmer)'

    @property
    def location(self):
        return f'{self.village}, {self.district}, {self.state}'


class BuyerProfile(models.Model):
    """Profile for a buyer who purchases agricultural products."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='buyer_profile')
    full_name = models.CharField(max_length=100)
    mobile = models.CharField(max_length=15, validators=[
        RegexValidator(r'^\+?\d{10,15}$', 'Enter a valid mobile number.')
    ])
    email = models.EmailField(blank=True)
    delivery_address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10, validators=[
        RegexValidator(r'^\d{6}$', 'Enter a valid 6-digit Indian PIN code.')
    ])
    profile_photo = models.ImageField(upload_to='buyers/profiles/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Buyer Profile'
        verbose_name_plural = 'Buyer Profiles'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.full_name} (Buyer)'
