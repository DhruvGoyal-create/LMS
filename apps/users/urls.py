"""
Users app URL configuration.

These are FRONTEND UI routes for authentication pages.
API routes are in apps.api.urls under /api/auth/
"""
from django.urls import path
from . import views

urlpatterns = [
    # Authentication UI Pages
    path('login/', views.LoginView.as_view(), name='login'),
    path('register/', views.RegisterView.as_view(), name='register'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
]
