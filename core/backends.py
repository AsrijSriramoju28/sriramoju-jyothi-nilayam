# core/backends.py
from django.contrib.auth.backends import BaseBackend
from django.contrib.auth.hashers import check_password
from .models import User

class TenantBackend(BaseBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        try:
            # Find the user by their username (or email, if you prefer)
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            # No user found, authentication fails
            return None

        # Check if the provided password is correct AND if the user is a tenant
        if check_password(password, user.password) and user.is_tenant:
            # If both are true, authentication is successful
            return user
        
        # If password is wrong or user is not a tenant, authentication fails
        return None

    def get_user(self, user_id):
        """
        This method is required by Django's auth system to retrieve a user object.
        """
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None