# System Design

## Overview

The News Application allows readers to consume articles and
newsletters published by journalists and approved by editors.
It exposes both a web interface and a REST API for third-party
clients.

---

## User Roles

### Reader
- Views approved articles and newsletters.
- Subscribes to publishers and individual journalists.
- Receives email notifications when a subscribed journalist
  or publisher has an article approved.
- Cannot create, edit, or delete any content.

### Journalist
- Creates, updates, and deletes their own articles.
- Creates, updates, and deletes their own newsletters.
- Cannot approve articles (editor function only).
- Cannot modify content they do not own.

### Editor
- Reviews and approves submitted articles.
- Can update or delete any article or newsletter regardless
  of authorship.
- Cannot create new articles (journalist function).

---

## Core Models

### User (custom, extends AbstractUser)
- `role` (CharField): reader | journalist | editor
- `subscribed_publishers` (ManyToManyField → Publisher)
- `subscribed_journalists` (ManyToManyField → self)
- Assigned to a Django Group matching their role on save
  via a post_save signal.

### Publisher
- `name` (CharField)
- `editors` (ManyToManyField → User)
- `journalists` (ManyToManyField → User)

### Article
- `title` (CharField), `content` (TextField)
- `author` (ForeignKey → User)
- `publisher` (ForeignKey → Publisher, nullable)
- `created_at` (DateTimeField, auto)
- `approved` (BooleanField, default False)
- An article is either independent (no publisher) or
  attached to a publisher. Both are valid states.

### Newsletter
- `title` (CharField), `description` (TextField)
- `author` (ForeignKey → User)
- `created_at` (DateTimeField, auto)
- `articles` (ManyToManyField → Article)

---

## Database Normalisation (3NF)

**First Normal Form (1NF):** All tables have a single-column
primary key (auto BigAutoField). No repeating groups or
multi-valued columns. Each field holds one atomic value.

**Second Normal Form (2NF):** Every non-key attribute in each
table depends on the full primary key, not a subset. The
Article table has no partial dependencies — title, content,
approved, and created_at all depend solely on the article's
primary key.

**Third Normal Form (3NF):** No transitive dependencies.
Publisher data (name) is stored in the Publisher table, not
repeated inside Article rows. If a publisher's name changes,
it is updated in exactly one place. The User role is stored
on the User record; group membership is derived from it via
signal rather than stored redundantly.

**Many-to-many relationships** are normalised through Django's
implicit junction tables:
- `user_subscribed_publishers` (User ↔ Publisher)
- `user_subscribed_journalists` (User ↔ User)
- `publisher_editors` (Publisher ↔ User)
- `publisher_journalists` (Publisher ↔ User)
- `newsletter_articles` (Newsletter ↔ Article)

---

## Article Approval Flow

1. Journalist submits article via web form or API.
   Article is created with `approved=False`.
2. Editor views unapproved articles in the web interface
   and navigates to the approve URL.
3. The `approve_article` view sets `approved=True` and saves.
4. Unique subscriber emails are collected from:
   - Readers subscribed to the article's publisher.
   - Readers subscribed to the article's author.
5. A notification email is sent to all subscribers.
6. A POST request is sent to `/api/approved/` to log the
   approval event internally.
7. Steps 5 and 6 fail silently — approval is not blocked
   by email or API failures.

---

## REST API Design

Base path: `/api/`
Authentication: DRF Token (obtain via `POST /api/token/`)

| Method | Path | Role | Description |
|--------|------|------|-------------|
| GET | /api/articles/ | All | List approved articles |
| GET | /api/articles/subscribed/ | Reader | Subscribed articles |
| GET | /api/articles/<id>/ | All | Single article |
| POST | /api/articles/create/ | Journalist | Create article |
| PUT | /api/articles/<id>/update/ | Journalist (own) / Editor | Update |
| DELETE | /api/articles/<id>/delete/ | Journalist (own) / Editor | Delete |
| GET | /api/newsletters/ | All | List newsletters |
| GET | /api/newsletters/<id>/ | All | Single newsletter |
| POST | /api/newsletters/create/ | Journalist / Editor | Create |
| PUT | /api/newsletters/<id>/update/ | Journalist (own) / Editor | Update |
| DELETE | /api/newsletters/<id>/delete/ | Journalist (own) / Editor | Delete |
| POST | /api/token/ | Public | Obtain auth token |

---

## Technology Stack

- Backend: Django 6.x
- API: Django REST Framework
- Authentication: DRF Token Authentication
- Database: MariaDB
- Frontend: Django Templates + CSS
