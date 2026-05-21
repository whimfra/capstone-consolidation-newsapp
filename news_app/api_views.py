"""REST API views for the news app."""

from django.db.models import Q
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.decorators import (
    api_view,
    permission_classes,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Article, Newsletter
from .serializers import (
    ArticleCreateUpdateSerializer,
    ArticleSerializer,
    NewsletterCreateUpdateSerializer,
    NewsletterSerializer,
)
from .utils import is_editor, is_journalist, is_reader, owns_article


# ---------- ARTICLE ENDPOINTS ---------- #

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_all_articles(request):
    """
    GET /api/articles/

    Return a list of all approved articles.
    Accessible to all authenticated users.
    """
    articles = Article.objects.filter(
        approved=True
    ).select_related('author', 'publisher')

    serializer = ArticleSerializer(articles, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_subscribed_articles(request):
    """
    GET /api/articles/subscribed/

    Return approved articles from the reader's subscribed
    publishers and journalists. Restricted to readers only.
    """
    user = request.user

    if not is_reader(user):
        return Response(
            {'error': 'Only readers can access this endpoint.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    publishers = user.subscribed_publishers.all()
    journalists = user.subscribed_journalists.all()

    # Single query using Q() instead of a union, which
    # avoids issuing two separate SELECT statements.
    articles = Article.objects.filter(
        Q(publisher__in=publishers) | Q(author__in=journalists),
        approved=True,
    ).select_related('author', 'publisher').distinct()

    serializer = ArticleSerializer(articles, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_single_article(request, article_id):
    """
    GET /api/articles/<id>/

    Retrieve a single approved article by its ID.
    Returns 403 if the article has not been approved yet.
    """
    article = get_object_or_404(
        Article.objects.select_related('author', 'publisher'),
        id=article_id,
    )

    if not article.approved:
        return Response(
            {'error': 'Article not approved.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    serializer = ArticleSerializer(article)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_article(request):
    """
    POST /api/articles/create/

    Create a new article. Restricted to journalists only.
    The author is set automatically from the request user.
    Returns 201 on success with the created article data.
    """
    if not is_journalist(request.user):
        return Response(
            {'error': 'Only journalists can create articles.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    serializer = ArticleCreateUpdateSerializer(data=request.data)

    if serializer.is_valid():
        article = serializer.save(author=request.user)
        return Response(
            ArticleSerializer(article).data,
            status=status.HTTP_201_CREATED,
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST,
    )


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_article(request, article_id):
    """
    PUT /api/articles/<id>/update/

    Update an existing article. Editors may update any article.
    Journalists may only update articles they authored.
    Returns 403 for readers or if a journalist tries to edit
    another journalist's article.
    """
    article = get_object_or_404(Article, id=article_id)

    if is_reader(request.user):
        return Response(
            {'error': 'Readers cannot update articles.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    if is_journalist(request.user) and not owns_article(
        request.user, article
    ):
        return Response(
            {
                'error': (
                    'Journalists can only update '
                    'their own articles.'
                )
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    serializer = ArticleCreateUpdateSerializer(
        article, data=request.data
    )

    if serializer.is_valid():
        updated_article = serializer.save()
        return Response(ArticleSerializer(updated_article).data)

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST,
    )


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_article(request, article_id):
    """
    DELETE /api/articles/<id>/delete/

    Delete an article. Editors may delete any article.
    Journalists may only delete articles they authored.
    Returns 204 on success with a confirmation message.
    """
    article = get_object_or_404(Article, id=article_id)

    if is_reader(request.user):
        return Response(
            {'error': 'Readers cannot delete articles.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    if is_journalist(request.user) and not owns_article(
        request.user, article
    ):
        return Response(
            {
                'error': (
                    'Journalists can only delete '
                    'their own articles.'
                )
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    article.delete()
    return Response(
        {'message': 'Article deleted.'},
        status=status.HTTP_204_NO_CONTENT,
    )


# ---------- NEWSLETTER ENDPOINTS ---------- #

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_all_newsletters(request):
    """
    GET /api/newsletters/

    Return a list of all newsletters.
    Accessible to all authenticated users.
    """
    newsletters = Newsletter.objects.select_related(
        'author'
    ).prefetch_related('articles').all()

    serializer = NewsletterSerializer(newsletters, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_single_newsletter(request, newsletter_id):
    """
    GET /api/newsletters/<id>/

    Retrieve a single newsletter by its ID.
    Accessible to all authenticated users.
    """
    newsletter = get_object_or_404(
        Newsletter.objects.select_related(
            'author'
        ).prefetch_related('articles'),
        id=newsletter_id,
    )

    serializer = NewsletterSerializer(newsletter)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_newsletter(request):
    """
    POST /api/newsletters/create/

    Create a new newsletter. Restricted to journalists and
    editors. The author is set automatically from the request
    user. Returns 201 on success.
    """
    if is_reader(request.user):
        return Response(
            {
                'error': (
                    'Readers cannot create newsletters.'
                )
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    serializer = NewsletterCreateUpdateSerializer(
        data=request.data
    )

    if serializer.is_valid():
        newsletter = serializer.save(author=request.user)
        return Response(
            NewsletterSerializer(newsletter).data,
            status=status.HTTP_201_CREATED,
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST,
    )


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_newsletter(request, newsletter_id):
    """
    PUT /api/newsletters/<id>/update/

    Update an existing newsletter. Editors may update any
    newsletter. Journalists may only update their own.
    Returns 403 for readers.
    """
    newsletter = get_object_or_404(Newsletter, id=newsletter_id)

    if is_reader(request.user):
        return Response(
            {'error': 'Readers cannot update newsletters.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    if is_journalist(request.user) and (
        newsletter.author != request.user
    ):
        return Response(
            {
                'error': (
                    'Journalists can only update '
                    'their own newsletters.'
                )
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    serializer = NewsletterCreateUpdateSerializer(
        newsletter, data=request.data
    )

    if serializer.is_valid():
        updated = serializer.save()
        return Response(NewsletterSerializer(updated).data)

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST,
    )


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_newsletter(request, newsletter_id):
    """
    DELETE /api/newsletters/<id>/delete/

    Delete a newsletter. Editors may delete any newsletter.
    Journalists may only delete their own.
    Returns 204 on success.
    """
    newsletter = get_object_or_404(Newsletter, id=newsletter_id)

    if is_reader(request.user):
        return Response(
            {'error': 'Readers cannot delete newsletters.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    if is_journalist(request.user) and (
        newsletter.author != request.user
    ):
        return Response(
            {
                'error': (
                    'Journalists can only delete '
                    'their own newsletters.'
                )
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    newsletter.delete()
    return Response(
        {'message': 'Newsletter deleted.'},
        status=status.HTTP_204_NO_CONTENT,
    )
