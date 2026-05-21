"""URL configuration for the news app."""

from django.urls import path

from . import api_views, views


urlpatterns = [

    # ---------- AUTH ---------- #

    path(
        'register/',
        views.register,
        name='register',
    ),

    path(
        'login/',
        views.user_login,
        name='login',
    ),

    path(
        'logout/',
        views.user_logout,
        name='logout',
    ),

    # ---------- WEB VIEWS ---------- #

    path('', views.home, name='home'),

    path(
        'articles/',
        views.article_list,
        name='article_list',
    ),

    path(
        'articles/create/',
        views.create_article,
        name='create_article',
    ),

    path(
        'articles/pending/',
        views.pending_articles,
        name='pending_articles',
    ),

    path(
        'articles/<int:article_id>/',
        views.article_detail,
        name='article_detail',
    ),

    path(
        'articles/<int:article_id>/approve/',
        views.approve_article,
        name='approve_article',
    ),

    # ---------- INTERNAL LOGGING ---------- #

    # Single canonical approval logging endpoint.
    # Called internally by approve_article after each
    # approval. Accepts POST only via @require_POST.
    path(
        'api/approved/',
        views.approved_api,
        name='approved_api',
    ),

    # ---------- ARTICLE API ---------- #

    # Static paths must come before parameterised paths so
    # Django does not try to match "subscribed" or "create"
    # as integer article IDs.

    path(
        'api/articles/',
        api_views.get_all_articles,
        name='api_get_articles',
    ),

    path(
        'api/articles/subscribed/',
        api_views.get_subscribed_articles,
        name='api_get_subscribed_articles',
    ),

    path(
        'api/articles/create/',
        api_views.create_article,
        name='api_create_article',
    ),

    path(
        'api/articles/<int:article_id>/',
        api_views.get_single_article,
        name='api_get_single_article',
    ),

    path(
        'api/articles/<int:article_id>/update/',
        api_views.update_article,
        name='api_update_article',
    ),

    path(
        'api/articles/<int:article_id>/delete/',
        api_views.delete_article,
        name='api_delete_article',
    ),

    # ---------- NEWSLETTER API ---------- #

    path(
        'api/newsletters/',
        api_views.get_all_newsletters,
        name='api_get_newsletters',
    ),

    path(
        'api/newsletters/create/',
        api_views.create_newsletter,
        name='api_create_newsletter',
    ),

    path(
        'api/newsletters/<int:newsletter_id>/',
        api_views.get_single_newsletter,
        name='api_get_single_newsletter',
    ),

    path(
        'api/newsletters/<int:newsletter_id>/update/',
        api_views.update_newsletter,
        name='api_update_newsletter',
    ),

    path(
        'api/newsletters/<int:newsletter_id>/delete/',
        api_views.delete_newsletter,
        name='api_delete_newsletter',
    ),
]
