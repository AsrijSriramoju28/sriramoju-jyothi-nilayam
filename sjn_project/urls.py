# sjn_project/urls.py
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('core.urls')), # Our API endpoints
    path('auth/', include('djoser.urls')), # Djoser URLs
    path('auth/', include('djoser.urls.authtoken')), # DRF login/logout views
]