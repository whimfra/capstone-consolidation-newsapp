"""Models for the news application."""

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    """
    Custom user model with role-based behavior.

    Roles:
        - reader: Can view content and subscribe
        - journalist: Can create content
        - editor: Can approve/edit/delete content

    Reader fields:
        - subscriptions to publishers
        - subscriptions to journalists

    Journalist fields:
        - reverse relations via Article and Newsletter
    """

    ROLE_CHOICES = (
        ('reader', 'Reader'),
        ('journalist', 'Journalist'),
        ('editor', 'Editor'),
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
    )

    # Reader subscriptions
    subscribed_publishers = models.ManyToManyField(
        'Publisher',
        blank=True,
        related_name='subscribed_readers',
    )

    subscribed_journalists = models.ManyToManyField(
        'self',
        blank=True,
        symmetrical=False,
        related_name='journalist_subscribers',
    )

    def __str__(self):
        """Return username and role."""
        return f"{self.username} ({self.role})"


class Publisher(models.Model):
    """
    Represents a publishing organization.

    A publisher can have:
        - multiple editors
        - multiple journalists
    """

    name = models.CharField(max_length=255)

    editors = models.ManyToManyField(
        User,
        related_name='editor_publishers',
        blank=True,
    )

    journalists = models.ManyToManyField(
        User,
        related_name='journalist_publishers',
        blank=True,
    )

    def __str__(self):
        """Return the publisher name."""
        return self.name


class Article(models.Model):
    """
    Represents a news article.

    An article must belong to:
        - a journalist (author)
        - optionally a publisher

    Fields:
        title: Article title
        content: Full article text
        author: Journalist who wrote the article
        publisher: Publisher (optional)
        created_at: Timestamp
        approved: Whether editor approved the article
    """

    title = models.CharField(max_length=255)
    content = models.TextField()

    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='articles',
    )

    publisher = models.ForeignKey(
        Publisher,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='articles',
    )

    created_at = models.DateTimeField(auto_now_add=True)

    approved = models.BooleanField(default=False)

    def __str__(self):
        """Return the article title."""
        return self.title


class Newsletter(models.Model):
    """
    Represents a curated collection of articles.

    Created by journalists or editors.

    Fields:
        title: Newsletter title
        description: Summary of newsletter
        created_at: Timestamp
        author: Creator of newsletter
        articles: Many-to-many relation to Article
    """

    title = models.CharField(max_length=255)
    description = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='newsletters',
    )

    articles = models.ManyToManyField(
        Article,
        related_name='newsletters',
        blank=True,
    )

    def __str__(self):
        """Return the newsletter title."""
        return self.title


class ApprovalLog(models.Model):
    """
    Audit log of article approval events.

    Created by the /api/approved/ endpoint each time an
    editor approves an article. Provides a persistent record
    of what was approved and when.

    Fields:
        article_id: ID of the approved article.
        title: Title of the article at time of approval.
        approved_at: Timestamp of the approval event.
    """

    article_id = models.IntegerField()
    title = models.CharField(max_length=255)
    approved_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        """Return a readable summary of the log entry."""
        return (
            f"Approval log: '{self.title}' "
            f"(article {self.article_id}) "
            f"at {self.approved_at}"
        )
