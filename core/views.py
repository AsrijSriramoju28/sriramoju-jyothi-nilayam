# core/views.py
from rest_framework import viewsets, permissions
from .models import TenantProfile, Bill, Complaint
from .serializers import TenantProfileSerializer, BillSerializer, ComplaintSerializer

# Custom permission to only allow owners of an object or admins to edit it.
class IsOwnerOrAdmin(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        # Admin users can access any object
        if request.user.is_staff:
            return True
        # The object's tenant must be the user making the request
        return obj.tenant == request.user

# ViewSet for Admins to view all tenant profiles
class TenantProfileViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = TenantProfile.objects.all()
    serializer_class = TenantProfileSerializer
    permission_classes = [permissions.IsAdminUser] # Only admins can list all tenants

class BillViewSet(viewsets.ModelViewSet):
    serializer_class = BillSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        """
        This view should return a list of all the bills
        for the currently authenticated user.
        Admins can see all bills.
        """
        user = self.request.user
        if user.is_staff:
            return Bill.objects.all()
        return Bill.objects.filter(tenant=user)

class ComplaintViewSet(viewsets.ModelViewSet):
    serializer_class = ComplaintSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        """

        This view should return a list of all the complaints
        for the currently authenticated user.
        Admins can see all complaints.
        """
        user = self.request.user
        if user.is_staff:
            return Complaint.objects.all()
        return Complaint.objects.filter(tenant=user)