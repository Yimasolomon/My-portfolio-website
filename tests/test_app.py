import base64
import sys

import pytest

PASSWORD = "test-password-123"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """A fresh app with its own empty database for every test."""
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("ADMIN_PASSWORD", PASSWORD)
    sys.modules.pop("app", None)
    import app as app_module

    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def login_headers(password=PASSWORD):
    token = base64.b64encode(f"admin:{password}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


VALID = {"name": "Ada", "email": "ada@example.com", "message": "Hello there"}


@pytest.mark.parametrize("path", ["/", "/about", "/projects", "/contact"])
def test_public_pages_load(client, path):
    assert client.get(path).status_code == 200


def test_unknown_page_returns_404(client):
    assert client.get("/nope").status_code == 404


def test_valid_message_is_saved(client):
    response = client.post("/contact", data=VALID)
    assert response.status_code == 302
    page = client.get("/admin/messages", headers=login_headers())
    assert b"Hello there" in page.data


@pytest.mark.parametrize(
    "bad",
    [
        {**VALID, "name": ""},
        {**VALID, "email": "not-an-email"},
        {**VALID, "message": "x" * 2001},
    ],
)
def test_invalid_message_is_rejected(client, bad):
    response = client.post("/contact", data=bad)
    assert response.status_code == 400
    page = client.get("/admin/messages", headers=login_headers())
    assert b"No messages yet" in page.data


def test_spam_honeypot_is_not_saved(client):
    client.post("/contact", data={**VALID, "website": "http://spam.example"})
    page = client.get("/admin/messages", headers=login_headers())
    assert b"No messages yet" in page.data


def test_admin_is_locked_without_login(client):
    assert client.get("/admin/messages").status_code == 401


def test_admin_rejects_wrong_password(client):
    page = client.get("/admin/messages", headers=login_headers("wrong"))
    assert page.status_code == 401


def test_admin_stays_locked_when_no_password_is_configured(client, monkeypatch):
    monkeypatch.delenv("ADMIN_PASSWORD")
    assert client.get("/admin/messages", headers=login_headers("")).status_code == 401


def test_visitor_html_is_escaped(client):
    client.post("/contact", data={**VALID, "message": "<b>hello</b>"})
    html = client.get("/admin/messages", headers=login_headers()).data.decode()
    assert "&lt;b&gt;hello&lt;/b&gt;" in html
    assert "<b>hello</b>" not in html


def test_photo_is_shown_only_when_configured(client, monkeypatch):
    import app as app_module

    monkeypatch.setitem(app_module.SITE, "photo", "")
    assert b"hero-photo" not in client.get("/").data

    monkeypatch.setitem(app_module.SITE, "photo", "images/profile.jpg")
    monkeypatch.setitem(app_module.SITE, "photo_alt", "Portrait of the owner")
    html = client.get("/").data.decode()
    assert 'src="/static/images/profile.jpg"' in html
    assert "Portrait of the owner" in html