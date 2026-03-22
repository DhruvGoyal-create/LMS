"""
Dashboard views.
"""
from django.shortcuts import render, get_object_or_404
from django.views.generic import TemplateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import get_user_model

from apps.courses.models import Course, Enrollment
from apps.resources.models import Progress
from apps.users.models import ActivityLog

User = get_user_model()


class DashboardView(LoginRequiredMixin, TemplateView):
    """Main dashboard view."""
    template_name = 'dashboard/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        if user.is_student:
            context['enrollments'] = Enrollment.objects.filter(
                student=user
            ).select_related('course')[:6]
            context['recent_activities'] = ActivityLog.objects.filter(
                user=user
            ).order_by('-created_at')[:10]
            
            # Calculate stats
            enrollments = Enrollment.objects.filter(student=user)
            context['total_courses'] = enrollments.count()
            context['completed_courses'] = enrollments.filter(status='completed').count()
            context['in_progress_courses'] = enrollments.filter(status='active').count()
            
        elif user.is_instructor:
            context['my_courses'] = Course.objects.filter(instructor=user)[:6]
            context['total_students'] = Enrollment.objects.filter(
                course__instructor=user
            ).values('student').distinct().count()
        
        return context


class MyCoursesView(LoginRequiredMixin, TemplateView):
    """My courses view."""
    template_name = 'dashboard/my_courses.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        if user.is_student:
            context['enrollments'] = Enrollment.objects.filter(
                student=user
            ).select_related('course', 'course__instructor')
        elif user.is_instructor:
            context['courses'] = Course.objects.filter(instructor=user)
        
        return context


class CourseDetailView(LoginRequiredMixin, View):
    """Course detail view for students."""
    template_name = 'dashboard/course_detail.html'
    
    def get(self, request, slug):
        course = get_object_or_404(Course, slug=slug)
        
        # Check if user has access
        enrollment = None
        if request.user.is_student:
            enrollment = Enrollment.objects.filter(
                student=request.user,
                course=course
            ).first()
        
        context = {
            'course': course,
            'enrollment': enrollment,
            'modules': course.modules.filter(is_published=True).prefetch_related('lessons'),
        }
        return render(request, self.template_name, context)


class ProfileView(LoginRequiredMixin, TemplateView):
    """User profile view."""
    template_name = 'dashboard/profile.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user'] = self.request.user
        return context


class SettingsView(LoginRequiredMixin, TemplateView):
    """User settings view."""
    template_name = 'dashboard/settings.html'


class CourseExploreView(LoginRequiredMixin, TemplateView):
    """Course explore/discovery view."""
    template_name = 'dashboard/course_explore.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from apps.courses.models import Category, Course
        
        context['categories'] = Category.objects.filter(is_active=True)
        context['featured_courses'] = Course.objects.filter(
            status='published',
            is_featured=True
        ).select_related('instructor')[:6]
        context['popular_courses'] = Course.objects.filter(
            status='published'
        ).order_by('-enrollment_count').select_related('instructor')[:8]
        
        return context


class NotificationsView(LoginRequiredMixin, TemplateView):
    """User notifications view."""
    template_name = 'dashboard/notifications.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Get user's notifications (you'll need to create a Notification model)
        context['notifications'] = []
        return context
