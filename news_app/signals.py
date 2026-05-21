"""Signal handlers for the news application."""

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import Group

from .models import User


@receiver(post_save, sender=User)
def assign_user_to_group(sender, instance, created, **kwargs):
    """
    Assign user to the correct group based on role.

    Triggered after a User instance is saved. Clears any
    existing group memberships and assigns the user to the
    group that matches their role.

    Ensures one role per user and clean group membership.
    Groups may not exist on first migrate, so DoesNotExist
    is caught silently.
    """
    if not instance.role:
        return

    role_to_group = {
        'reader': 'Reader',
        'editor': 'Editor',
        'journalist': 'Journalist',
    }

    group_name = role_to_group.get(instance.role)

    if not group_name:
        return

    try:
        group = Group.objects.get(name=group_name)

        # Clear existing groups (enforce single role).
        instance.groups.clear()

        # Assign the correct group.
        instance.groups.add(group)

    except Group.DoesNotExist:
        # Groups may not exist yet during early setup.
        pass
