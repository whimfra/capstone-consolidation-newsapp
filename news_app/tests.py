"""
Automated unit tests for the news app REST API.

Covers:
- Authentication requirements
- Role-based access control (reader, journalist, editor)
- Reader subscription filtering
- Article CRUD operations
- Newsletter CRUD operations
- Journalist ownership enforcement
- Article approval workflow and ApprovalLog persistence
- Failure cases (unapproved content, invalid IDs, wrong roles)
"""

import json
from unittest.mock import patch

from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import ApprovalLog, Article, Newsletter, Publisher, User


class BaseAPITestCase(APITestCase):
    """
    Shared test fixtures used by all test classes.

    Creates one user of each role, a publisher, an approved
    article linked to that publisher, and an unapproved draft.
    Each user is issued a DRF auth token.
    """

    def setUp(self):
        """Set up users, tokens, publisher, and articles."""
        self.reader = User.objects.create_user(
            username='reader',
            password='pass1234',
            role='reader',
        )

        self.journalist = User.objects.create_user(
            username='journalist',
            password='pass1234',
            role='journalist',
        )

        self.journalist2 = User.objects.create_user(
            username='journalist2',
            password='pass1234',
            role='journalist',
        )

        self.editor = User.objects.create_user(
            username='editor',
            password='pass1234',
            role='editor',
        )

        self.reader_token = Token.objects.create(
            user=self.reader
        )
        self.journalist_token = Token.objects.create(
            user=self.journalist
        )
        self.journalist2_token = Token.objects.create(
            user=self.journalist2
        )
        self.editor_token = Token.objects.create(
            user=self.editor
        )

        self.publisher = Publisher.objects.create(
            name='Test Publisher'
        )

        self.article = Article.objects.create(
            title='Test Article',
            content='Content here.',
            author=self.journalist,
            publisher=self.publisher,
            approved=True,
        )

        self.unapproved_article = Article.objects.create(
            title='Draft Article',
            content='Draft content.',
            author=self.journalist,
            approved=False,
        )

        self.newsletter = Newsletter.objects.create(
            title='Test Newsletter',
            description='A newsletter.',
            author=self.journalist,
        )
        self.newsletter.articles.add(self.article)


# ---------- AUTHENTICATION TESTS ---------- #

class AuthenticationTests(BaseAPITestCase):
    """Tests that unauthenticated requests are rejected."""

    def test_unauthenticated_request_is_rejected(self):
        """
        Confirm that GET /api/articles/ returns 401 when no
        token is provided, enforcing authentication on all
        API endpoints.
        """
        response = self.client.get('/api/articles/')
        self.assertEqual(response.status_code, 401)

    def test_token_endpoint_returns_token(self):
        """
        Confirm that POST /api/token/ returns a token for
        valid credentials, allowing clients to authenticate.
        """
        response = self.client.post(
            '/api/token/',
            {'username': 'reader', 'password': 'pass1234'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('token', response.data)

    def test_invalid_credentials_rejected(self):
        """
        Confirm that POST /api/token/ returns 400 when the
        password is incorrect, preventing unauthorised access.
        """
        response = self.client.post(
            '/api/token/',
            {'username': 'reader', 'password': 'wrongpass'},
        )
        self.assertEqual(response.status_code, 400)


# ---------- READER TESTS ---------- #

class ReaderTests(BaseAPITestCase):
    """Tests for reader role permissions and subscriptions."""

    def setUp(self):
        """Authenticate as reader before each test."""
        super().setUp()
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.reader_token.key}'
        )

    def test_reader_can_list_approved_articles(self):
        """
        Confirm that a reader can retrieve the list of all
        approved articles from GET /api/articles/.
        """
        response = self.client.get('/api/articles/')
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(response.data), 1)

    def test_reader_can_retrieve_single_article(self):
        """
        Confirm that a reader can retrieve a single approved
        article by its ID from GET /api/articles/<id>/.
        """
        url = f'/api/articles/{self.article.id}/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['title'], 'Test Article')

    def test_reader_cannot_create_article(self):
        """
        Confirm that a reader is refused when attempting to
        create an article via POST /api/articles/create/,
        returning 403 Forbidden.
        """
        response = self.client.post(
            '/api/articles/create/',
            {'title': 'Attempt', 'content': 'Attempt'},
        )
        self.assertEqual(response.status_code, 403)

    def test_reader_cannot_update_article(self):
        """
        Confirm that a reader is refused when attempting to
        update an article via PUT /api/articles/<id>/update/.
        """
        url = f'/api/articles/{self.article.id}/update/'
        response = self.client.put(
            url, {'title': 'Hacked', 'content': 'Hacked'}
        )
        self.assertEqual(response.status_code, 403)

    def test_reader_cannot_delete_article(self):
        """
        Confirm that a reader is refused when attempting to
        delete an article via DELETE /api/articles/<id>/delete/.
        """
        url = f'/api/articles/{self.article.id}/delete/'
        response = self.client.delete(url)
        self.assertEqual(response.status_code, 403)

    def test_subscribed_articles_from_publisher(self):
        """
        Confirm that GET /api/articles/subscribed/ returns the
        approved article when the reader is subscribed to its
        publisher.
        """
        self.reader.subscribed_publishers.add(self.publisher)
        response = self.client.get('/api/articles/subscribed/')
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(response.data), 1)

    def test_subscribed_articles_from_journalist(self):
        """
        Confirm that GET /api/articles/subscribed/ returns the
        approved article when the reader is subscribed to the
        article's author (journalist).
        """
        self.reader.subscribed_journalists.add(self.journalist)
        response = self.client.get('/api/articles/subscribed/')
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(response.data), 1)

    def test_subscribed_articles_empty_with_no_subscriptions(
        self,
    ):
        """
        Confirm that GET /api/articles/subscribed/ returns an
        empty list when the reader has no subscriptions.
        """
        response = self.client.get('/api/articles/subscribed/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 0)

    def test_non_reader_cannot_access_subscribed_endpoint(self):
        """
        Confirm that a journalist receives 403 when calling
        GET /api/articles/subscribed/, as this endpoint is
        reserved for readers only.
        """
        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f'Token {self.journalist_token.key}'
            )
        )
        response = self.client.get('/api/articles/subscribed/')
        self.assertEqual(response.status_code, 403)


# ---------- JOURNALIST TESTS ---------- #

class JournalistTests(BaseAPITestCase):
    """Tests for journalist role permissions and ownership."""

    def setUp(self):
        """Authenticate as journalist before each test."""
        super().setUp()
        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f'Token {self.journalist_token.key}'
            )
        )

    def test_journalist_can_create_article(self):
        """
        Confirm that a journalist can create a new article via
        POST /api/articles/create/, receiving 201 Created.
        """
        response = self.client.post(
            '/api/articles/create/',
            {'title': 'New Article', 'content': 'New content.'},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.data['title'], 'New Article'
        )

    def test_journalist_can_update_own_article(self):
        """
        Confirm that a journalist can update an article they
        authored via PUT /api/articles/<id>/update/.
        """
        url = f'/api/articles/{self.article.id}/update/'
        response = self.client.put(
            url,
            {'title': 'Updated Title', 'content': 'Updated.'},
        )
        self.assertEqual(response.status_code, 200)

    def test_journalist_cannot_update_others_article(self):
        """
        Confirm that a journalist receives 403 when attempting
        to update an article authored by a different journalist.
        """
        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f'Token {self.journalist2_token.key}'
            )
        )
        url = f'/api/articles/{self.article.id}/update/'
        response = self.client.put(
            url,
            {'title': 'Stolen', 'content': 'Stolen.'},
        )
        self.assertEqual(response.status_code, 403)

    def test_journalist_can_delete_own_article(self):
        """
        Confirm that a journalist can delete an article they
        authored via DELETE /api/articles/<id>/delete/.
        """
        url = f'/api/articles/{self.article.id}/delete/'
        response = self.client.delete(url)
        self.assertEqual(response.status_code, 204)

    def test_journalist_cannot_delete_others_article(self):
        """
        Confirm that a journalist receives 403 when attempting
        to delete an article authored by a different journalist.
        """
        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f'Token {self.journalist2_token.key}'
            )
        )
        url = f'/api/articles/{self.article.id}/delete/'
        response = self.client.delete(url)
        self.assertEqual(response.status_code, 403)

    def test_journalist_can_create_newsletter(self):
        """
        Confirm that a journalist can create a newsletter via
        POST /api/newsletters/create/, receiving 201 Created.
        """
        response = self.client.post(
            '/api/newsletters/create/',
            {
                'title': 'My Newsletter',
                'description': 'Weekly digest.',
                'articles': [],
            },
        )
        self.assertEqual(response.status_code, 201)


# ---------- EDITOR TESTS ---------- #

class EditorTests(BaseAPITestCase):
    """Tests for editor role permissions."""

    def setUp(self):
        """Authenticate as editor before each test."""
        super().setUp()
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.editor_token.key}'
        )

    def test_editor_can_update_any_article(self):
        """
        Confirm that an editor can update any article regardless
        of authorship via PUT /api/articles/<id>/update/.
        """
        url = f'/api/articles/{self.article.id}/update/'
        response = self.client.put(
            url,
            {
                'title': 'Editor Revised',
                'content': 'Revised content.',
            },
        )
        self.assertEqual(response.status_code, 200)

    def test_editor_can_delete_any_article(self):
        """
        Confirm that an editor can delete any article regardless
        of authorship via DELETE /api/articles/<id>/delete/.
        """
        url = f'/api/articles/{self.article.id}/delete/'
        response = self.client.delete(url)
        self.assertEqual(response.status_code, 204)

    def test_editor_can_update_any_newsletter(self):
        """
        Confirm that an editor can update any newsletter
        regardless of authorship.
        """
        url = (
            f'/api/newsletters/{self.newsletter.id}/update/'
        )
        response = self.client.put(
            url,
            {
                'title': 'Edited Newsletter',
                'description': 'Updated.',
                'articles': [],
            },
        )
        self.assertEqual(response.status_code, 200)

    def test_editor_can_delete_any_newsletter(self):
        """
        Confirm that an editor can delete any newsletter
        regardless of authorship.
        """
        url = (
            f'/api/newsletters/{self.newsletter.id}/delete/'
        )
        response = self.client.delete(url)
        self.assertEqual(response.status_code, 204)


# ---------- NEWSLETTER TESTS ---------- #

class NewsletterTests(BaseAPITestCase):
    """Tests for newsletter retrieval and access control."""

    def setUp(self):
        """Authenticate as reader before each test."""
        super().setUp()
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.reader_token.key}'
        )

    def test_reader_can_list_newsletters(self):
        """
        Confirm that a reader can retrieve the full list of
        newsletters from GET /api/newsletters/.
        """
        response = self.client.get('/api/newsletters/')
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(response.data), 1)

    def test_reader_can_retrieve_single_newsletter(self):
        """
        Confirm that a reader can retrieve a single newsletter
        by ID from GET /api/newsletters/<id>/.
        """
        url = f'/api/newsletters/{self.newsletter.id}/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data['title'], 'Test Newsletter'
        )

    def test_reader_cannot_create_newsletter(self):
        """
        Confirm that a reader receives 403 when attempting to
        create a newsletter via POST /api/newsletters/create/.
        """
        response = self.client.post(
            '/api/newsletters/create/',
            {'title': 'Attempt', 'description': 'Attempt.'},
        )
        self.assertEqual(response.status_code, 403)


# ---------- APPROVAL TESTS ---------- #

class ApprovalTests(BaseAPITestCase):
    """Tests for the article approval workflow."""

    def setUp(self):
        """Log in as editor using session auth before each test."""
        super().setUp()
        self.client.login(username='editor', password='pass1234')

    @patch('news_app.views.send_mail')
    @patch('news_app.views.requests.post')
    def test_editor_can_approve_article(
        self, mock_post, mock_mail
    ):
        """
        Confirm that an editor approving an article via POST
        sets approved=True on the article and redirects (302).
        Mocks email sending and the internal API POST so the
        test is not dependent on external services.
        """
        url = reverse(
            'approve_article',
            args=[self.unapproved_article.id],
        )
        response = self.client.post(url)
        self.unapproved_article.refresh_from_db()

        self.assertTrue(self.unapproved_article.approved)
        self.assertEqual(response.status_code, 302)

    @patch('news_app.views.send_mail')
    @patch('news_app.views.requests.post')
    def test_approval_get_request_rejected(
        self, mock_post, mock_mail
    ):
        """
        Confirm that a GET request to the approve_article URL
        returns 405 Method Not Allowed, enforcing that article
        approval can only happen via a POST form submission.
        """
        url = reverse(
            'approve_article',
            args=[self.unapproved_article.id],
        )
        response = self.client.get(url)
        self.unapproved_article.refresh_from_db()

        # Article must NOT be approved via a GET request.
        self.assertFalse(self.unapproved_article.approved)
        self.assertEqual(response.status_code, 405)

    @patch('news_app.views.send_mail')
    @patch('news_app.views.requests.post')
    def test_approval_sends_email_to_subscribers(
        self, mock_post, mock_mail
    ):
        """
        Confirm that approving an article via POST triggers
        send_mail when subscribers exist. The reader is
        subscribed to the journalist author, so an email
        should be sent.
        """
        self.reader.email = 'reader@test.com'
        self.reader.save()
        self.reader.subscribed_journalists.add(self.journalist)

        url = reverse(
            'approve_article',
            args=[self.unapproved_article.id],
        )
        self.client.post(url)

        mock_mail.assert_called_once()

    @patch('news_app.views.send_mail')
    @patch('news_app.views.requests.post')
    def test_approval_posts_to_internal_api(
        self, mock_post, mock_mail
    ):
        """
        Confirm that approving an article via POST triggers a
        POST request to the internal /api/approved/ endpoint,
        logging the approval event.
        """
        url = reverse(
            'approve_article',
            args=[self.unapproved_article.id],
        )
        self.client.post(url)

        mock_post.assert_called_once()

    def test_non_editor_cannot_approve_article(self):
        """
        Confirm that a journalist is refused access to the
        article approval view, receiving a redirect (302 to
        login) rather than an approval action.
        """
        self.client.logout()
        self.client.login(
            username='journalist', password='pass1234'
        )
        url = reverse(
            'approve_article',
            args=[self.unapproved_article.id],
        )
        response = self.client.post(url)

        self.unapproved_article.refresh_from_db()
        self.assertFalse(self.unapproved_article.approved)
        self.assertEqual(response.status_code, 302)


# ---------- APPROVAL LOG TESTS ---------- #

class ApprovalLogTests(BaseAPITestCase):
    """
    Tests for the ApprovalLog model and /api/approved/ endpoint.

    Verifies that the endpoint persists log entries to the
    database rather than just acknowledging the request.
    """

    def test_approval_log_endpoint_saves_record(self):
        """
        Confirm that POST /api/approved/ with a valid JSON
        body creates an ApprovalLog record in the database
        and returns 200 with the log entry's details.
        """
        payload = json.dumps({
            'id': self.article.id,
            'title': self.article.title,
        })

        response = self.client.post(
            '/api/approved/',
            data=payload,
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()['status'], 'logged'
        )
        self.assertIn('log_id', response.json())

        # Verify the record actually exists in the database.
        self.assertTrue(
            ApprovalLog.objects.filter(
                article_id=self.article.id
            ).exists()
        )

    def test_approval_log_stores_correct_data(self):
        """
        Confirm that the ApprovalLog record saved by
        POST /api/approved/ contains the correct article_id
        and title from the request body.
        """
        payload = json.dumps({
            'id': self.article.id,
            'title': self.article.title,
        })

        self.client.post(
            '/api/approved/',
            data=payload,
            content_type='application/json',
        )

        log = ApprovalLog.objects.get(
            article_id=self.article.id
        )
        self.assertEqual(log.title, self.article.title)
        self.assertIsNotNone(log.approved_at)

    def test_approval_log_endpoint_rejects_get(self):
        """
        Confirm that GET /api/approved/ returns 405 Method
        Not Allowed, enforcing that the log endpoint only
        accepts POST requests.
        """
        response = self.client.get('/api/approved/')
        self.assertEqual(response.status_code, 405)

    def test_approval_log_endpoint_rejects_missing_id(self):
        """
        Confirm that POST /api/approved/ without an article_id
        returns 400 Bad Request rather than creating a broken
        log entry with no associated article.
        """
        payload = json.dumps({'title': 'No ID here'})

        response = self.client.post(
            '/api/approved/',
            data=payload,
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)

    def test_approval_log_endpoint_rejects_invalid_json(self):
        """
        Confirm that POST /api/approved/ with a malformed
        body returns 400 Bad Request and does not create
        any log entries.
        """
        log_count_before = ApprovalLog.objects.count()

        response = self.client.post(
            '/api/approved/',
            data='not valid json }{',
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            ApprovalLog.objects.count(), log_count_before
        )

    def test_multiple_approvals_create_multiple_logs(self):
        """
        Confirm that calling POST /api/approved/ twice creates
        two separate log entries, preserving the full audit
        trail rather than overwriting existing records.
        """
        payload = json.dumps({
            'id': self.article.id,
            'title': self.article.title,
        })

        self.client.post(
            '/api/approved/',
            data=payload,
            content_type='application/json',
        )
        self.client.post(
            '/api/approved/',
            data=payload,
            content_type='application/json',
        )

        count = ApprovalLog.objects.filter(
            article_id=self.article.id
        ).count()
        self.assertEqual(count, 2)


# ---------- FAILURE CASE TESTS ---------- #

class FailureTests(BaseAPITestCase):
    """Negative tests covering invalid requests and edge cases."""

    def setUp(self):
        """Authenticate as reader before each test."""
        super().setUp()
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.reader_token.key}'
        )

    def test_unapproved_article_returns_403(self):
        """
        Confirm that requesting an unapproved article via
        GET /api/articles/<id>/ returns 403 Forbidden,
        preventing readers from viewing unpublished content.
        """
        url = f'/api/articles/{self.unapproved_article.id}/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)

    def test_nonexistent_article_returns_404(self):
        """
        Confirm that requesting a non-existent article ID via
        GET /api/articles/<id>/ returns 404 Not Found.
        """
        response = self.client.get('/api/articles/9999/')
        self.assertEqual(response.status_code, 404)

    def test_nonexistent_newsletter_returns_404(self):
        """
        Confirm that requesting a non-existent newsletter ID
        via GET /api/newsletters/<id>/ returns 404 Not Found.
        """
        response = self.client.get('/api/newsletters/9999/')
        self.assertEqual(response.status_code, 404)

    def test_create_article_without_title_returns_400(self):
        """
        Confirm that POST /api/articles/create/ returns 400
        when required fields are missing from the request body.
        """
        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f'Token {self.journalist_token.key}'
            )
        )
        response = self.client.post(
            '/api/articles/create/',
            {'content': 'Missing title.'},
        )
        self.assertEqual(response.status_code, 400)


# ---------- WEB AUTH VIEW TESTS ---------- #

class WebAuthTests(BaseAPITestCase):
    """
    Tests for the web-based register and login views.

    These tests exercise the HTML form endpoints rather than
    the API token endpoint, verifying that users can create
    accounts and start sessions through the browser UI.
    """

    def test_register_page_loads(self):
        """
        Confirm that GET /register/ returns 200 and renders
        the registration form for unauthenticated visitors.
        """
        response = self.client.get('/register/')
        self.assertEqual(response.status_code, 200)

    def test_register_creates_user_and_redirects(self):
        """
        Confirm that a valid POST to /register/ creates a new
        user in the database and redirects to home (302).
        """
        response = self.client.post(
            '/register/',
            {
                'username': 'newreader',
                'email': 'new@example.com',
                'password': 'testpass123',
                'role': 'reader',
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            User.objects.filter(username='newreader').exists()
        )

    def test_register_duplicate_username_shows_error(self):
        """
        Confirm that registering with an already-taken username
        returns 200 with an error message rather than creating
        a duplicate user.
        """
        response = self.client.post(
            '/register/',
            {
                'username': 'reader',
                'email': 'other@example.com',
                'password': 'testpass123',
                'role': 'reader',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'already taken')

    def test_register_invalid_role_shows_error(self):
        """
        Confirm that submitting an invalid role value returns
        200 with an error, preventing account creation with
        an unsupported role.
        """
        response = self.client.post(
            '/register/',
            {
                'username': 'baduser',
                'email': 'bad@example.com',
                'password': 'testpass123',
                'role': 'superuser',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'valid role')

    def test_login_page_loads(self):
        """
        Confirm that GET /login/ returns 200 and renders the
        login form for unauthenticated visitors.
        """
        response = self.client.get('/login/')
        self.assertEqual(response.status_code, 200)

    def test_login_valid_credentials_redirects(self):
        """
        Confirm that a valid POST to /login/ starts a session
        and redirects to home (302).
        """
        response = self.client.post(
            '/login/',
            {'username': 'reader', 'password': 'pass1234'},
        )
        self.assertEqual(response.status_code, 302)

    def test_login_invalid_credentials_shows_error(self):
        """
        Confirm that incorrect credentials return 200 with an
        error message rather than starting a session.
        """
        response = self.client.post(
            '/login/',
            {
                'username': 'reader',
                'password': 'wrongpassword',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid')

    def test_logout_ends_session(self):
        """
        Confirm that POST /logout/ ends the user's session
        and redirects to home (302).
        """
        self.client.login(
            username='reader', password='pass1234'
        )
        response = self.client.post('/logout/')
        self.assertEqual(response.status_code, 302)

    def test_pending_articles_accessible_to_editor(self):
        """
        Confirm that an authenticated editor can access the
        pending articles page and receive 200.
        """
        self.client.login(
            username='editor', password='pass1234'
        )
        response = self.client.get('/articles/pending/')
        self.assertEqual(response.status_code, 200)

    def test_pending_articles_blocked_for_journalist(self):
        """
        Confirm that a journalist is blocked from the pending
        articles page, receiving 403 Forbidden.
        """
        self.client.login(
            username='journalist', password='pass1234'
        )
        response = self.client.get('/articles/pending/')
        self.assertEqual(response.status_code, 403)
