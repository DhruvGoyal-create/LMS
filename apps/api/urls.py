"""
API URL configuration.

All API endpoints are prefixed with /api/

Structure:
- /api/auth/          → Authentication endpoints
- /api/courses/       → Course management
- /api/dashboard/     → Dashboard data
- /api/users/         → User management
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenBlacklistView,
)

from . import views

# Router for ViewSets
router = DefaultRouter()
router.register(r'users', views.UserViewSet, basename='user')
router.register(r'courses', views.CourseViewSet, basename='course')
router.register(r'categories', views.CategoryViewSet, basename='category')
router.register(r'enrollments', views.EnrollmentViewSet, basename='enrollment')
router.register(r'resources', views.ResourceViewSet, basename='resource')
router.register(r'progress', views.ProgressViewSet, basename='progress')

urlpatterns = [
    # ==================== AUTHENTICATION ====================
    path('auth/register/', views.RegisterView.as_view(), name='api-register'),
    path('auth/login/', TokenObtainPairView.as_view(), name='api-login'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='api-token-refresh'),
    path('auth/logout/', TokenBlacklistView.as_view(), name='api-logout'),
    path('auth/me/', views.CurrentUserView.as_view(), name='api-current-user'),
    path('auth/change-password/', views.ChangePasswordView.as_view(), name='api-change-password'),
    
    # ==================== DASHBOARD API ====================
    path('dashboard/', views.DashboardDataView.as_view(), name='api-dashboard'),
    path('dashboard/stats/', views.DashboardStatsView.as_view(), name='api-dashboard-stats'),
    path('dashboard/activity/', views.ActivityLogView.as_view(), name='api-dashboard-activity'),
    path('dashboard/my-courses/', views.MyCoursesView.as_view(), name='api-my-courses'),
    
    # ==================== ROUTER ENDPOINTS ====================
    path('', include(router.urls)),
]
