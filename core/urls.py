# core/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TenantProfileViewSet, BillViewSet, ComplaintViewSet

router = DefaultRouter()
router.register(r'tenants', TenantProfileViewSet)
router.register(r'bills', BillViewSet, basename='bill')
router.register(r'complaints', ComplaintViewSet, basename='complaint')

urlpatterns = [
    path('', include(router.urls)),
]