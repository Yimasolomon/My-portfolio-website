# Portfolio website

A Flask portfolio with Home, About, Projects and Contact pages. The contact form validates input and saves messages to SQLite. A password-protected page lets the owner read them.

Built with Python, Flask, Jinja templates, SQLite and plain CSS (variables, light and dark mode).

## Run it on your computer

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000

To read saved messages, set a password before starting the server, then visit `/admin/messages` and enter any username with that password:

```bash
export ADMIN_PASSWORD="a-long-password-you-choose"
python app.py
```

Without `ADMIN_PASSWORD`, the admin page stays locked.

## Edit your content

Everything visitors read is in `data.py`: your name, tagline, about text, skills, projects and links. Search the file for `EDIT` and fill in those lines.

Colours and fonts are the variables at the top of `static/css/style.css`.

## Run the tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Settings (environment variables)

| Name | Purpose |
|---|---|
| `ADMIN_PASSWORD` | Password for `/admin/messages`. Required to open that page. |
| `DATABASE_PATH` | Where the SQLite file lives. Default: `messages.db` |
| `FLASK_DEBUG` | Set to `1` on your laptop only. Never on a live site. |

Never put real passwords in code or commit a `.env` file.

## Deploying

Start command: `gunicorn app:app` (also in `Procfile`). Set `ADMIN_PASSWORD` in the host's environment settings.

Many free hosting plans reset the disk when the app restarts, which would erase `messages.db`. Check your host's current terms, and point `DATABASE_PATH` at a persistent disk if it offers one.

## Ideas for later

CSRF protection on the form, emailing yourself new messages, and moving projects into the database with an admin page.
