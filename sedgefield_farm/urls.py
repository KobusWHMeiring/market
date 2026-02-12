"""
URL configuration for sedgefield_farm project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from store.admin import admin_site as harvest_admin

urlpatterns = [
    path('admin/', admin.site.urls),
    path('harvest/', harvest_admin.urls),  # Harvest Mode custom admin
    path('', include('store.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
