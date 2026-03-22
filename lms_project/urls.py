"""
Main URL configuration for lms_project.

URL Structure:
- /                   → Landing page (public)
- /login/             → Login page (UI)
- /register/          → Registration page (UI)
- /logout/            → Logout action
- /dashboard/         → User dashboard (UI)
- /api/               → All API endpoints
- /api/auth/          → Authentication APIs
- /admin/             → Django admin
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from apps.users.views import LandingPageView, StartingPageView

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # Public Pages
    path('', StartingPageView.as_view(), name='starting-page'),
    path('landing/', LandingPageView.as_view(), name='landing-page'),
    
    # Authentication UI (frontend pages)
    path('', include('apps.users.urls')),
    
    # Dashboard UI (frontend pages)
    path('dashboard/', include('apps.dashboard.urls')),
    
    # API Endpoints (all API routes under /api/)
    path('api/', include('apps.api.urls')),
    
    # API Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

# Serve media and static files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
