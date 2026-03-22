"""
Signal handlers for the users app.
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model

User = get_user_model()


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Handle post-save actions for User model.
    Can be extended to create related profiles.
    """
    if created:
        # Add any initialization logic here
        pass
