# Flask Tech Blog

A community blog for tech discussions and research, built with Flask. Members publish posts and follow the authors they like, and a personalized sidebar adapts to what they read and write.

![Python 3.14+](https://img.shields.io/badge/python-3.14%2B-3776AB?logo=python&logoColor=white)
![Flask 3.1](https://img.shields.io/badge/flask-3.1-000000?logo=flask&logoColor=white)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

## Contents

- [Features](#features)
- [Tech stack](#tech-stack)
- [Getting started](#getting-started)
- [Configuration](#configuration)
- [Usage](#usage)
- [Project structure](#project-structure)
- [Troubleshooting](#troubleshooting)
- [License](#license)

## Features

**Posts**

- Create, edit and delete posts; only the author can change or remove a post
- Paginated home page, newest posts first
- A public page for each author, listing their posts

**Accounts**

- Registration, and login with a "Remember Me" option
- Editable username, email and profile picture (JPG or PNG, scaled down to fit 125×125 pixels)
- Password reset by email, using a single-use link that expires after 30 minutes

**Community**

- Follow and unfollow authors
- Suggestions of who to follow, ranked by number of posts
- An About page with live community stats, top contributors, getting-started steps and an FAQ

**Personalized sidebar**

- Latest posts from the authors you follow
- Number of posts published since your last visit
- Posts you viewed recently
- A calendar of the days you posted this month

Guests see a site-wide version of the sidebar. The app also has its own 403, 404 and 500 error pages.

## Tech stack

| Area | Tools |
|---|---|
| Web framework | Flask, with blueprints and an application factory |
| Database | SQLite through Flask-SQLAlchemy |
| Authentication | Flask-Login, Flask-Bcrypt |
| Forms | Flask-WTF, email-validator |
| Email | Flask-Mail over Gmail SMTP |
| Images | Pillow |
| Front end | Jinja2 templates, Bootstrap 4 (loaded from a CDN), custom CSS |
| Tooling | uv, Black, isort, pre-commit |

## Getting started

### Prerequisites

- [Python](https://www.python.org/downloads/) 3.14 or newer
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- [Git](https://git-scm.com/downloads)

### Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/stanley-agwu/flask-tech-blog.git
   cd flask-tech-blog
   ```

2. Install the dependencies into a virtual environment:

   ```bash
   uv sync
   ```

3. Create your `.env` file from the template:

   ```bash
   # macOS / Linux
   cp .env.example .env
   ```

   ```powershell
   # Windows PowerShell
   Copy-Item .env.example .env
   ```

4. Generate a secret key and set it as `SECRET_KEY` in `.env`:

   ```bash
   uv run python -c "import secrets; print(secrets.token_hex(32))"
   ```

5. Start the app:

   ```bash
   uv run run.py
   ```

Open <http://127.0.0.1:5000>. The database and its tables are created on the first start.

## Configuration

Settings are read from environment variables, or from `.env` in the project root.

| Variable | Required | Purpose |
|---|---|---|
| `SECRET_KEY` | Yes | Signs sessions, CSRF tokens and password-reset links. Keep it private. |
| `SQLALCHEMY_DATABASE_URI` | Yes | Database location. `sqlite:///site.db` is stored at `src/instance/site.db`. |
| `EMAIL_USER` | For password reset | Gmail address that sends the reset emails. |
| `EMAIL_PASSWORD` | For password reset | [App Password](https://support.google.com/accounts/answer/185833) for that account, not its normal password. |

To use another mail provider, change `MAIL_SERVER` and `MAIL_PORT` in [`config.py`](src/flask_tech_blog/config.py).

## Usage

1. Choose **Register** and create an account, then log in.
2. Choose **New Post** to publish your first post.
3. Open an author's page, or use the sidebar suggestions, to follow someone. Suggestions appear once other members have posted.
4. Choose **Account** to update your details or upload a profile picture.

While developing, run the app in debug mode for automatic reloads and in-browser error pages:

```bash
uv run flask --app run run --debug
```

Both commands start Flask's development server, which is not meant for production.

## Project structure

```text
flask-tech-blog/
├── run.py                  # Entry point
├── pyproject.toml          # Metadata, dependencies and tool settings
├── uv.lock                 # Locked dependency versions
├── .env.example            # Template for .env
└── src/
    ├── instance/           # SQLite database (created at runtime, not in Git)
    └── flask_tech_blog/
        ├── __init__.py     # Application factory and extensions
        ├── config.py       # Settings read from the environment
        ├── constants.py    # Shared names and limits
        ├── models.py       # User, Post and followers tables
        ├── users/          # Accounts, login, follows, password reset
        ├── posts/          # Create, read, update and delete posts
        ├── main/           # Home and About pages, sidebar data
        ├── errors/         # 403, 404 and 500 handlers
        ├── templates/      # Jinja2 templates
        └── static/         # CSS and profile images
```

## Troubleshooting

**`KeyError: 'SECRET_KEY'` or `KeyError: 'SQLALCHEMY_DATABASE_URI'`**
The variable is missing. Check that `.env` exists in the project root and sets both.

**A `SyntaxError` on startup, or uv rejects the Python version**
The app needs Python 3.14 or newer. Run `uv python install 3.14`, then `uv sync`.

**Requesting a password reset shows the server error page**
The email could not be sent. Check that `EMAIL_USER` and `EMAIL_PASSWORD` are set, and that the password is a Gmail App Password.

**Port 5000 is already in use**
Pick another port: `uv run flask --app run run --port 5001`.

**`no such column` after changing a model**
On startup the app creates missing tables but never alters existing ones. Back up the database, then add the new column to the existing table yourself.

## License

Released under the [MIT License](LICENSE).
