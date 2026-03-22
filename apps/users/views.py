"""
Views for the users app.
"""
from django.shortcuts import render, redirect
from django.views.generic import TemplateView, View
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy


class StartingPageView(View):
    """
    Starting page that redirects based on authentication status.
    """
    def get(self, request):
        if request.user.is_authenticated:
            return redirect('dashboard:home')
        return redirect('landing-page')


class LandingPageView(TemplateView):
    """
    Landing page for the LMS - product overview.
    """
    template_name = 'users/landing.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Welcome to LMS'
        context['features'] = [
            {
                'icon': 'book',
                'title': 'Rich Courses',
                'description': 'Access a wide variety of courses from expert instructors.'
            },
            {
                'icon': 'users',
                'title': 'Expert Instructors',
                'description': 'Learn from industry professionals with real-world experience.'
            },
            {
                'icon': 'chart-line',
                'title': 'Track Progress',
                'description': 'Monitor your learning journey with detailed progress tracking.'
            },
            {
                'icon': 'certificate',
                'title': 'Certificates',
                'description': 'Earn certificates upon course completion.'
            },
        ]
        return context


class LoginView(View):
    """
    Custom login view.
    """
    template_name = 'users/login.html'
    
    def get(self, request):
        if request.user.is_authenticated:
            return redirect('dashboard:home')
        return render(request, self.template_name)
    
    def post(self, request):
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        user = authenticate(request, email=email, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name}!')
            return redirect('dashboard:home')
        else:
            messages.error(request, 'Invalid email or password.')
            return render(request, self.template_name)


class RegisterView(View):
    """
    Custom registration view.
    """
    template_name = 'users/register.html'
    
    def get(self, request):
        if request.user.is_authenticated:
            return redirect('dashboard:home')
        return render(request, self.template_name)
    
    def post(self, request):
        # Registration logic handled by API
        return render(request, self.template_name)


class LogoutView(LoginRequiredMixin, View):
    """
    Custom logout view.
    """
    def get(self, request):
        logout(request)
        messages.success(request, 'You have been logged out successfully.')
        return redirect('landing-page')
