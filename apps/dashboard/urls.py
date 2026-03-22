"""
Dashboard URL configuration.

These are FRONTEND UI routes for the dashboard.
All dashboard API routes are in apps.api.urls under /api/dashboard/
"""
from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    # Main Dashboard
    path('', views.DashboardView.as_view(), name='home'),
    
    # Courses
    path('courses/', views.MyCoursesView.as_view(), name='courses'),
    path('courses/<slug:slug>/', views.CourseDetailView.as_view(), name='course-detail'),
    path('explore/', views.CourseExploreView.as_view(), name='explore'),
    
    # User Profile & Settings
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('settings/', views.SettingsView.as_view(), name='settings'),
    
    # Notifications
    path('notifications/', views.NotificationsView.as_view(), name='notifications'),
]
