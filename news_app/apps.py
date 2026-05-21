"""App configuration for the news application."""

from django.apps import AppConfig


class NewsAppConfig(AppConfig):
    """
    App configuration for the news app.

    Imports signals on startup and attempts to create
    groups and permissions. The permission setup is wrapped
    in a try/except so that it does not crash on the very
    first `migrate` run, when the database tables do not
    yet exist.
    """

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'news_app'

    def ready(self):
        """
        Run startup logic after the app registry is populated.

        Imports signal handlers so they are registered, then
        attempts to create permission groups. The group setup
        is skipped silently if the database is not yet ready,
        which happens during the initial migration run.
        """
        import news_app.signals  # noqa: F401

        try:
            from .permissions_setup import (
                create_groups_permissions,
            )
            create_groups_permissions()
        except Exception:
            # Tables may not exist yet on first migrate.
            pass
