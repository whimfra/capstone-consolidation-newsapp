from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

from .models import Article, Newsletter


def create_groups_permissions():
    """
    Create groups and assign permissions.
    Runs safely multiple times (idempotent).
    """

    # Get content types
    article_ct = ContentType.objects.get_for_model(Article)
    newsletter_ct = ContentType.objects.get_for_model(Newsletter)

    # ---------------- READER ---------------- #
    reader_group, _ = Group.objects.get_or_create(name='Reader')

    # Reader: view only
    reader_perms = Permission.objects.filter(
        content_type__in=[article_ct, newsletter_ct],
        codename__startswith='view_'
    )
    reader_group.permissions.set(reader_perms)

    # ---------------- EDITOR ---------------- #
    editor_group, _ = Group.objects.get_or_create(name='Editor')

    editor_perms = Permission.objects.filter(
        content_type__in=[article_ct, newsletter_ct],
        codename__in=[
            'view_article',
            'change_article',
            'delete_article',
            'view_newsletter',
            'change_newsletter',
            'delete_newsletter',
        ]
    )
    editor_group.permissions.set(editor_perms)

    # ---------------- JOURNALIST ---------------- #
    journalist_group, _ = Group.objects.get_or_create(
        name='Journalist'
    )

    journalist_perms = Permission.objects.filter(
        content_type__in=[article_ct, newsletter_ct],
        codename__in=[
            'add_article',
            'view_article',
            'change_article',
            'delete_article',
            'add_newsletter',
            'view_newsletter',
            'change_newsletter',
            'delete_newsletter',
        ]
    )
    journalist_group.permissions.set(journalist_perms)