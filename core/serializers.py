# core/serializers.py
from rest_framework import serializers
from .models import TenantProfile, Bill, Complaint, User

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email']

class TenantProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    class Meta:
        model = TenantProfile
        fields = ['id', 'user', 'apartment_number', 'phone_number']

class BillSerializer(serializers.ModelSerializer):
    # Hide tenant field on write, automatically set it to the current user
    tenant = serializers.HiddenField(default=serializers.CurrentUserDefault())
    
    class Meta:
        model = Bill
        fields = ['id', 'tenant', 'bill_type', 'amount', 'due_date', 'status', 'created_at']
        read_only_fields = ['status'] # Status should be updated by admin, not tenants

class ComplaintSerializer(serializers.ModelSerializer):
    tenant = serializers.HiddenField(default=serializers.CurrentUserDefault())
    
    class Meta:
        model = Complaint
        fields = ['id', 'tenant', 'title', 'description', 'status', 'created_at']
        read_only_fields = ['status'] # Status updated by admin