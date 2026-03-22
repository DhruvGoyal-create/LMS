"""
Notification service for handling user notifications.
"""
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings


class NotificationService:
    """Service class for sending notifications."""
    
    @staticmethod
    def send_course_enrollment_email(user, course):
        """Send email notification when user enrolls in a course."""
        subject = f'Welcome to {course.title}!'
        message = render_to_string('emails/course_enrollment.html', {
            'user': user,
            'course': course,
        })
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=message,
        )
    
    @staticmethod
    def send_course_completion_email(user, course):
        """Send email notification when user completes a course."""
        subject = f'Congratulations on completing {course.title}!'
        message = render_to_string('emails/course_completion.html', {
            'user': user,
            'course': course,
        })
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=message,
        )
    
    @staticmethod
    def send_welcome_email(user):
        """Send welcome email to new users."""
        subject = 'Welcome to EduPro LMS!'
        message = render_to_string('emails/welcome.html', {
            'user': user,
        })
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=message,
        )
