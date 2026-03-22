"""
Celery tasks for the resources app.
"""
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings

from apps.courses.models import Enrollment
from apps.users.models import ActivityLog


@shared_task
def send_course_enrollment_email(enrollment_id):
    """
    Send email notification when a student enrolls in a course.
    """
    try:
        enrollment = Enrollment.objects.select_related('student', 'course').get(id=enrollment_id)
        
        subject = f'Welcome to {enrollment.course.title}!'
        message = f'''
        Hi {enrollment.student.first_name},
        
        You have successfully enrolled in "{enrollment.course.title}".
        
        Start learning today and track your progress in your dashboard.
        
        Happy Learning!
        The LMS Team
        '''
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[enrollment.student.email],
            fail_silently=True,
        )
        return f"Enrollment email sent to {enrollment.student.email}"
    except Enrollment.DoesNotExist:
        return "Enrollment not found"


@shared_task
def send_course_completion_email(enrollment_id):
    """
    Send email notification when a student completes a course.
    """
    try:
        enrollment = Enrollment.objects.select_related('student', 'course').get(id=enrollment_id)
        
        subject = f'Congratulations! You completed {enrollment.course.title}'
        message = f'''
        Hi {enrollment.student.first_name},
        
        Congratulations on completing "{enrollment.course.title}"!
        
        You can download your certificate from your dashboard.
        
        Keep up the great work!
        The LMS Team
        '''
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[enrollment.student.email],
            fail_silently=True,
        )
        return f"Completion email sent to {enrollment.student.email}"
    except Enrollment.DoesNotExist:
        return "Enrollment not found"


@shared_task
def cleanup_old_activity_logs(days=90):
    """
    Clean up activity logs older than specified days.
    """
    from datetime import timedelta
    from django.utils import timezone
    
    cutoff_date = timezone.now() - timedelta(days=days)
    deleted_count, _ = ActivityLog.objects.filter(created_at__lt=cutoff_date).delete()
    
    return f"Deleted {deleted_count} old activity logs"


@shared_task
def update_course_statistics():
    """
    Update course enrollment counts and ratings.
    """
    from apps.courses.models import Course
    from django.db.models import Avg, Count
    
    courses = Course.objects.all()
    updated = 0
    
    for course in courses:
        # Update enrollment count
        enrollment_count = Enrollment.objects.filter(course=course).count()
        
        # Update rating
        rating_data = course.enrollments.filter(review__isnull=False).aggregate(
            avg_rating=Avg('review__rating'),
            rating_count=Count('review')
        )
        
        course.enrollment_count = enrollment_count
        course.rating_average = rating_data['avg_rating'] or 0.0
        course.rating_count = rating_data['rating_count'] or 0
        course.save(update_fields=['enrollment_count', 'rating_average', 'rating_count'])
        updated += 1
    
    return f"Updated statistics for {updated} courses"
