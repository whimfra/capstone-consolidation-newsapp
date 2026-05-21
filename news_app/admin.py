"""Admin panel registration for the news app."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import ApprovalLog, Article, Newsletter, Publisher, User


class CustomUserAdmin(UserAdmin):
    """
    Custom admin for User model.

    Adds role and subscription fields to the standard
    Django user admin interface.
    """

    fieldsets = UserAdmin.fieldsets + (
        (
            'Role & Subscriptions',
            {
                'fields': (
                    'role',
                    'subscribed_publishers',
                    'subscribed_journalists',
                ),
            },
        ),
    )


@admin.register(ApprovalLog)
class ApprovalLogAdmin(admin.ModelAdmin):
    """
    Read-only admin view for ApprovalLog entries.

    Displays all approval events with their timestamps.
    Log entries are not editable through the admin panel
    as they serve as an immutable audit trail.
    """

    list_display = ('article_id', 'title', 'approved_at')
    list_filter = ('approved_at',)
    search_fields = ('title',)
    readonly_fields = ('article_id', 'title', 'approved_at')

    def has_add_permission(self, request):
        """Prevent manual creation of log entries."""
        return False

    def has_change_permission(self, request, obj=None):
        """Prevent editing of log entries."""
        return False


admin.site.register(User, CustomUserAdmin)
admin.site.register(Publisher)
admin.site.register(Article)
admin.site.register(Newsletter)
