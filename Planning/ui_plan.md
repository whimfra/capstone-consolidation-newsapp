# UI / UX Plan

## Layout Structure

All pages use a shared base template:
- Navigation bar at top
- Content centered in container
- Footer at bottom

---

## Template Structure

- Base Template:
  - news_project/templates/base.html

- App Templates:
  - news_app/templates/news/home.html
  - news_app/templates/news/article_list.html
  - news_app/templates/news/article_detail.html
  - news_app/templates/news/create_article.html

---

## Pages

### Home Page
- Welcome message
- Navigation links
- Role-based options

### Article List Page
- List of approved articles
- Title, author, date
- Link to full article

### Article Detail Page
- Full content
- Author info
- Approval status (if editor)

### Dashboard (Role-Based)

#### Reader Dashboard
- View subscriptions
- View subscribed articles

#### Journalist Dashboard
- Create article
- Manage own articles
- Create newsletters

#### Editor Dashboard
- View unapproved articles
- Approve/reject articles

---

## UI Flow

- User visits Home
- Navigates to Article List
- Selects an Article
- Views Article Detail
- Journalist can create/edit content
- Editor can approve content

---

## Forms

- Login / Register
- Create Article
- Edit Article
- Newsletter creation

---

## Design Principles

- Simple navigation
- Clear hierarchy
- Minimal clutter
- Consistent layout