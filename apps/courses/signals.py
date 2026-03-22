"""
Signal handlers for the courses app.
"""
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from .models import Enrollment, Review
from apps.resources.tasks import send_course_enrollment_email, send_course_completion_email


@receiver(post_save, sender=Enrollment)
def handle_enrollment_save(sender, instance, created, **kwargs):
    """
    Handle post-save actions for Enrollment model.
    """
    if created:
        # Send enrollment email
        send_course_enrollment_email.delay(str(instance.id))
    
    # Check if course was just completed
    if instance.status == 'completed' and instance.completed_at:
        # Send completion email
        send_course_completion_email.delay(str(instance.id))


@receiver(post_save, sender=Review)
def handle_review_save(sender, instance, created, **kwargs):
    """
    Update course rating when a review is saved.
    """
    if created or instance.is_approved:
        course = instance.enrollment.course
        course.update_rating()
