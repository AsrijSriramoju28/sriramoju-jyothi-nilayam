# core/models.py
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings

# 1. Custom User Model for Admin and Tenants
class User(AbstractUser):
    is_tenant = models.BooleanField(default=False)

    def __str__(self):
        return self.username

# 2. Tenant Profile with a one-to-one link to a User
class TenantProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    apartment_number = models.CharField(max_length=10)
    phone_number = models.CharField(max_length=15, unique=True)
    
    def __str__(self):
        return f"Profile of {self.user.first_name} {self.user.last_name} in Apt {self.apartment_number}"

# 3. Bill Model with a foreign key to a User (Tenant)
class Bill(models.Model):
    BILL_TYPE_CHOICES = [
        ('RENT', 'Rent'),
        ('WATER', 'Water'),
        ('ELECTRICITY', 'Electricity'),
    ]
    STATUS_CHOICES = [
        ('UNPAID', 'Unpaid'),
        ('PAID', 'Paid'),
    ]
    
    tenant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bills')
    bill_type = models.CharField(max_length=20, choices=BILL_TYPE_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='UNPAID')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    payment_link = models.URLField(max_length=500, blank=True, null=True)
    payment_id = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.bill_type} Bill for {self.tenant.username} - {self.status}"

# 4. Complaint Model with a foreign key to a User (Tenant)
class Complaint(models.Model):
    STATUS_CHOICES = [
        ('OPEN', 'Open'),
        ('IN_PROGRESS', 'In Progress'),
        ('RESOLVED', 'Resolved'),
    ]
    
    tenant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='complaints')
    title = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Complaint '{self.title}' by {self.tenant.username}"