"""Shared role-checking utilities for the news app."""


def is_reader(user):
    """Return True if the user has the reader role."""
    return user.role == 'reader'


def is_journalist(user):
    """Return True if the user has the journalist role."""
    return user.role == 'journalist'


def is_editor(user):
    """Return True if the user has the editor role."""
    return user.role == 'editor'


def owns_article(user, article):
    """
    Return True if the user is the author of the article.

    Used to enforce that journalists can only modify their
    own articles, while editors may modify any article.
    """
    return article.author == user
