"""DRF serializers for the news app."""

from rest_framework import serializers

from .models import Article, Newsletter, Publisher, User


class UserSerializer(serializers.ModelSerializer):
    """
    Read-only serializer for the User model.

    Exposes public-safe fields only.
    """

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'role']


class PublisherSerializer(serializers.ModelSerializer):
    """Serializer for the Publisher model."""

    class Meta:
        model = Publisher
        fields = ['id', 'name']


class ArticleSerializer(serializers.ModelSerializer):
    """
    Read serializer for the Article model.

    Nests full author and publisher representations.
    Used for GET responses.
    """

    author = UserSerializer(read_only=True)
    publisher = PublisherSerializer(read_only=True)

    class Meta:
        model = Article
        fields = [
            'id',
            'title',
            'content',
            'author',
            'publisher',
            'created_at',
            'approved',
        ]


class ArticleCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Write serializer for creating and updating articles.

    The author field is excluded because it is set from the
    authenticated request user in the view.
    """

    class Meta:
        model = Article
        fields = ['title', 'content', 'publisher']

    def validate(self, data):
        """
        Validate article data.

        An article is valid whether or not it belongs to a
        publisher — independent articles have no publisher.
        """
        return data


class NewsletterCreateUpdateSerializer(
    serializers.ModelSerializer
):
    """
    Write serializer for creating and updating newsletters.

    The author field is excluded because it is set from the
    authenticated request user in the view.
    """

    class Meta:
        model = Newsletter
        fields = ['title', 'description', 'articles']


class NewsletterSerializer(serializers.ModelSerializer):
    """
    Read serializer for the Newsletter model.

    Nests full article and author representations.
    Used for GET responses.
    """

    articles = ArticleSerializer(many=True, read_only=True)
    author = UserSerializer(read_only=True)

    class Meta:
        model = Newsletter
        fields = [
            'id',
            'title',
            'description',
            'created_at',
            'author',
            'articles',
        ]
