"""Web views for the news app."""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import (
    authenticate,
    login,
    logout,
)
from django.contrib.auth.decorators import (
    login_required,
    user_passes_test,
)
from django.core.mail import send_mail
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

import requests

from .models import ApprovalLog, Article, User
from .utils import is_editor, is_journalist


# ---------- AUTH VIEWS ---------- #

def register(request):
    """
    Register a new user account.

    Accepts POST with username, email, password, and role.
    Validates that the username is not already taken, creates
    the user, and logs them in immediately. On GET, renders
    the registration form.

    Roles: reader, journalist, editor.
    """
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '').strip()
        role = request.POST.get('role', '').strip()

        valid_roles = ('reader', 'journalist', 'editor')

        if not username or not email \
                or not password or not role:
            return render(
                request,
                'news/register.html',
                {'error': 'All fields are required.'},
            )

        if role not in valid_roles:
            return render(
                request,
                'news/register.html',
                {'error': 'Please select a valid role.'},
            )

        if User.objects.filter(username=username).exists():
            return render(
                request,
                'news/register.html',
                {'error': 'Username already taken.'},
            )

        if User.objects.filter(email=email).exists():
            return render(
                request,
                'news/register.html',
                {'error': 'Email already registered.'},
            )

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=role,
        )

        login(request, user)
        return redirect('home')

    return render(request, 'news/register.html')


def user_login(request):
    """
    Log in an existing user.

    Accepts POST with username and password. Authenticates
    the user and starts a session. On GET, renders the login
    form. Redirects to home on success.
    """
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        if not username or not password:
            return render(
                request,
                'news/login.html',
                {'error': 'Both fields are required.'},
            )

        user = authenticate(
            request,
            username=username,
            password=password,
        )

        if user is not None:
            login(request, user)
            return redirect('home')

        return render(
            request,
            'news/login.html',
            {'error': 'Invalid username or password.'},
        )

    return render(request, 'news/login.html')


@login_required
def user_logout(request):
    """
    Log out the current user and redirect to home.

    Requires POST to protect against CSRF-based logout.
    A GET request renders a confirmation page.
    """
    if request.method == 'POST':
        logout(request)
        return redirect('home')

    return render(request, 'news/logout_confirm.html')


# ---------- PUBLIC VIEWS ---------- #

def home(request):
    """Render the homepage."""
    return render(request, 'home.html')


def article_list(request):
    """
    Display all approved articles.

    Only articles with approved=True are shown to the public.
    """
    articles = Article.objects.filter(
        approved=True
    ).select_related('author', 'publisher')

    return render(
        request,
        'news/article_list.html',
        {'articles': articles},
    )


def article_detail(request, article_id):
    """
    Display a single article by ID.

    Returns 403 if the article has not yet been approved,
    preventing unapproved content from being viewed directly.
    """
    article = get_object_or_404(
        Article.objects.select_related('author', 'publisher'),
        id=article_id,
    )

    if not article.approved:
        return HttpResponseForbidden(
            'Article not approved yet.'
        )

    return render(
        request,
        'news/article_detail.html',
        {'article': article},
    )


# ---------- JOURNALIST VIEWS ---------- #

@login_required
def create_article(request):
    """
    Allow journalists to submit new articles via a form.

    Only users with the journalist role may access this view.
    New articles are created with approved=False and must be
    reviewed by an editor before they appear publicly.
    """
    if not is_journalist(request.user):
        return HttpResponseForbidden(
            'Only journalists can create articles.'
        )

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        content = request.POST.get('content', '').strip()

        if not title or not content:
            return render(
                request,
                'news/create_article.html',
                {'error': 'All fields required.'},
            )

        Article.objects.create(
            title=title,
            content=content,
            author=request.user,
            approved=False,
        )

        return redirect('article_list')

    return render(request, 'news/create_article.html')


# ---------- EDITOR VIEWS ---------- #

def _is_editor(user):
    """
    Return True if the user is authenticated and an editor.

    Used as the test function for @user_passes_test.
    """
    return user.is_authenticated and is_editor(user)


@require_POST
@user_passes_test(_is_editor)
def approve_article(request, article_id):
    """
    Approve an article and notify subscribers.

    Accepts POST requests only. State-changing actions must
    never be performed via GET to prevent accidental or
    malicious triggering via link navigation.

    Steps performed on approval:
    1. Set article.approved = True.
    2. Collect emails of readers subscribed to the article's
       publisher and to the article's author (journalist).
    3. Send a notification email to all collected subscribers.
    4. POST article metadata to /api/approved/ to log the
       approval event and persist it to the database.

    If the article is already approved, redirects immediately.
    Email and API failures are caught silently so they do not
    block the approval action.
    """
    article = get_object_or_404(Article, id=article_id)

    if article.approved:
        return redirect(
            'article_detail', article_id=article.id
        )

    article.approved = True
    article.save()

    # Collect unique subscriber emails.
    subscribers = set()

    if article.publisher:
        for reader in (
            article.publisher.subscribed_readers.all()
        ):
            if reader.email:
                subscribers.add(reader.email)

    for reader in article.author.journalist_subscribers.all():
        if reader.email:
            subscribers.add(reader.email)

    # Notify subscribers by email.
    if subscribers:
        send_mail(
            subject=f'New Article: {article.title}',
            message=article.content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=list(subscribers),
            fail_silently=True,
        )

    # Log the approval via the internal API endpoint.
    try:
        requests.post(
            'http://127.0.0.1:8000/api/approved/',
            json={
                'id': article.id,
                'title': article.title,
            },
            timeout=2,
        )
    except Exception:
        pass

    return redirect('article_detail', article_id=article.id)


@login_required
def pending_articles(request):
    """
    Display all unapproved articles for editor review.

    Only editors may access this view. Renders a list of
    articles with approved=False so editors can submit the
    POST approval form for each one.
    """
    if not _is_editor(request.user):
        return HttpResponseForbidden(
            'Only editors can view pending articles.'
        )

    articles = Article.objects.filter(
        approved=False
    ).select_related('author', 'publisher')

    return render(
        request,
        'news/pending_articles.html',
        {'articles': articles},
    )


# ---------- INTERNAL ENDPOINTS ---------- #

@require_POST
def approved_api(request):
    """
    POST /api/approved/

    Internal endpoint that receives and persists approval
    events. Called by the approve_article view after an
    article is approved.

    Reads article_id and title from the JSON body and saves
    an ApprovalLog record so every approval is permanently
    recorded. Returns a JSON confirmation containing the
    newly created log entry's ID.

    Only accepts POST — GET requests return 405 automatically
    via the @require_POST decorator.
    """
    import json

    try:
        body = json.loads(request.body)
        article_id = body.get('id')
        title = body.get('title', '')
    except (json.JSONDecodeError, AttributeError):
        return JsonResponse(
            {'error': 'Invalid JSON body.'},
            status=400,
        )

    if not article_id:
        return JsonResponse(
            {'error': 'article_id is required.'},
            status=400,
        )

    log_entry = ApprovalLog.objects.create(
        article_id=article_id,
        title=title,
    )

    return JsonResponse({
        'status': 'logged',
        'log_id': log_entry.id,
        'article_id': log_entry.article_id,
        'title': log_entry.title,
        'approved_at': log_entry.approved_at.isoformat(),
    })
