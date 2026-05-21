# News Application

A Django-based news platform where readers consume content,
journalists publish it, and editors approve it. Includes a
full REST API with token authentication.

---

## Environment Variables

This project uses a `.env` file for secrets. **Never commit
your `.env` file to a public repository.**

Copy `.env.example` to `.env` and fill in your own values:

```
SECRET_KEY=your-secret-key-here
DB_NAME=news_db
DB_USER=news_user
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=3306
```

A reviewer copy of these values has been provided separately
in `credentials.txt` (not tracked by Git).

---

## Running with venv (Windows)

### Prerequisites
- Python 3.12+
- MariaDB or MySQL installed and running

### Steps

1. Create and activate a virtual environment:

```
python -m venv venv
venv\Scripts\activate
```

2. Install dependencies:

```
pip install -r requirements.txt
```

3. Create the database (run in your MySQL/MariaDB shell):

```sql
CREATE DATABASE news_db CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
CREATE USER 'news_user'@'localhost'
    IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON news_db.*
    TO 'news_user'@'localhost';
FLUSH PRIVILEGES;
```

4. Copy `.env.example` to `.env` and fill in your values.

5. Run migrations:

```
python manage.py migrate
```

6. Create a superuser (optional):

```
python manage.py createsuperuser
```

7. Start the server:

```
python manage.py runserver
```

Visit `http://127.0.0.1:8000` in your browser.

---

## Running with Docker

### Prerequisites
- Docker Desktop installed and running

### Steps

1. Copy `.env.example` to `.env` and fill in your values.
   For Docker, set `DB_HOST=host.docker.internal` so the
   container can reach your local database.

2. Build the Docker image:

```
docker build -t news-app .
```

3. Run the container:

```
docker run --env-file .env -p 8000:8000 news-app
```

4. Visit `http://localhost:8000` in your browser.

> **Note:** The container connects to a database on your
> host machine. Make sure the database exists and the
> credentials in your `.env` file are correct before
> running the container.

---

## Features

- Role-based access: Reader, Journalist, Editor
- Article submission and editor approval workflow
- Email notification to subscribers on approval
- Reader subscriptions to publishers and journalists
- Newsletter creation and management
- Full REST API with DRF token authentication
- Automated unit tests covering all roles and edge cases

---

## Running Tests

```
python manage.py test news_app
```

---

## Documentation

Sphinx-generated HTML documentation is located in the
`docs/` folder. Open `docs/_build/html/index.html` in
your browser to view it.
