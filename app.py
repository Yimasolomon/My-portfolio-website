"""Portfolio website: routes and contact form logic.

Your content lives in data.py. This file only decides what each URL does.
"""
import os
import re
import secrets
import sqlite3
from contextlib import closing

from flask import (
    Flask,
    Response,
    make_response,
    redirect,
    render_template,
    request,
    url_for,
)

from data import ABOUT, EDUCATION, PROJECTS, SITE, SKILLS

app = Flask(__name__)

DB_PATH = os.environ.get("DATABASE_PATH", "messages.db")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
FIELD_LIMITS = {"name": 100, "email": 254, "message": 2000}
FIELDS = tuple(FIELD_LIMITS)


# ---------------------------------------------------------------- database
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(get_connection()) as conn, conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def save_message(name, email, message):
    # The ? placeholders keep visitor text as data, which prevents SQL injection.
    with closing(get_connection()) as conn, conn:
        conn.execute(
            "INSERT INTO messages (name, email, message) VALUES (?, ?, ?)",
            (name, email, message),
        )


def get_messages():
    with closing(get_connection()) as conn:
        return conn.execute(
            "SELECT id, name, email, message, created_at "
            "FROM messages ORDER BY id DESC"
        ).fetchall()


init_db()


# ------------------------------------------------------------ helpers
@app.context_processor
def inject_site():
    return {"site": SITE}


@app.after_request
def add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


def validate_message(form):
    """Return an error message for the visitor, or None if the form is fine."""
    if not all(form.values()):
        return "Fill in your name, your email and your message."
    for field, limit in FIELD_LIMITS.items():
        if len(form[field]) > limit:
            return f"Your {field} is too long. Keep it under {limit} characters."
    if not EMAIL_PATTERN.match(form["email"]):
        return "Enter a valid email address, such as name@example.com."
    return None


def check_auth():
    """Admin login. The password comes from the ADMIN_PASSWORD environment variable."""
    password = os.environ.get("ADMIN_PASSWORD", "")
    auth = request.authorization
    if not password or auth is None:
        return False  # no password configured means the page stays locked
    supplied = auth.password or ""
    return secrets.compare_digest(supplied.encode(), password.encode())


# ------------------------------------------------------------- routes
@app.route("/")
def home():
    return render_template("home.html", projects=PROJECTS[:3], skills=SKILLS)


@app.route("/about")
def about():
    return render_template("about.html", about=ABOUT, education=EDUCATION, skills=SKILLS)


@app.route("/projects")
def projects_page():
    return render_template("projects.html", projects=PROJECTS)


@app.route("/contact", methods=["GET", "POST"])
def contact():
    error = None
    form = {field: "" for field in FIELDS}

    if request.method == "POST":
        form = {field: request.form.get(field, "").strip() for field in FIELDS}

        # Hidden "website" field: people never fill it in, many spam bots do.
        if request.form.get("website"):
            return redirect(url_for("contact", sent=1))

        error = validate_message(form)
        if error is None:
            save_message(**form)
            # Redirect after a successful POST so a refresh cannot resend it.
            return redirect(url_for("contact", sent=1))

        return render_template("contact.html", error=error, form=form, sent=False), 400

    return render_template(
        "contact.html", error=None, form=form, sent=request.args.get("sent") == "1"
    )


@app.route("/admin/messages")
def admin_messages():
    if not check_auth():
        return Response(
            "Login required", 401, {"WWW-Authenticate": 'Basic realm="Admin"'}
        )
    response = make_response(
        render_template("admin_messages.html", messages=get_messages())
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Robots-Tag"] = "noindex"
    return response


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(error):
    return render_template("500.html"), 500


if __name__ == "__main__":
    # Debug mode is for your laptop only. Set FLASK_DEBUG=1 to turn it on.
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
