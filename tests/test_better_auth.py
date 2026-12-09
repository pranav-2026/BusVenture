import io
import json

import pytest

import app.better_auth as ba


class _FakeResponse:
    def __init__(self, payload):
        self._body = json.dumps(payload).encode()

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture()
def mock_verify(monkeypatch):
    calls = {"count": 0, "payload": None}

    def make(payload):
        def fake_urlopen(req, timeout=None):
            calls["count"] += 1
            calls["payload"] = json.loads(req.data.decode())
            return _FakeResponse(payload)

        monkeypatch.setattr(ba.urllib.request, "urlopen", fake_urlopen)
        monkeypatch.setattr(ba, "BETTER_AUTH_VERIFICATION_URL", "https://auth.example.test/verify")
        return calls

    return make


def test_bearer_login_succeeds_and_role_is_not_trusted(app, client, mock_verify):
    mock_verify({
        "valid": True,
        "user": {"id": 9999, "name": "Via Provider", "email": "Prov@Example.com",
                 "email_verified": True, "role": "admin", "status": "suspended"},
    })
    resp = client.get("/passenger/dashboard", headers={"Authorization": "Bearer tok-1"})
    assert resp.status_code in (200, 302)
    from app.models import User
    user = User.query.filter_by(email="prov@example.com").first()
    assert user is not None
    assert user.role == "passenger"  # provider role must be ignored
    assert user.status == "active"


def test_unverified_email_rejected(app, client, mock_verify):
    calls = mock_verify({
        "valid": True,
        "user": {"email": "unverified@example.com", "email_verified": False},
    })
    resp = client.get("/passenger/dashboard", headers={"Authorization": "Bearer tok-2"})
    assert resp.status_code in (401, 302)
    from app.models import User
    assert User.query.filter_by(email="unverified@example.com").first() is None


def test_no_duplicate_verification_per_request(app, client, mock_verify):
    calls = mock_verify({
        "valid": True,
        "user": {"email": "dup@example.com", "email_verified": True},
    })

    @app.route("/_ba_probe")
    @ba.better_auth_required
    def probe():
        return "ok"

    resp = client.get("/_ba_probe", headers={"Authorization": "Bearer tok-3"})
    assert resp.status_code == 200
    assert calls["count"] == 1  # before_request + decorator share one verification


def test_cookie_session_preserved_without_bearer(app, client):
    from app.models import User
    user = User(name="Cookie User", email="cookie@example.com", role="passenger", status="active")
    user.set_password("password12345")
    from app.extensions import db
    db.session.add(user)
    db.session.commit()
    login_ui = client.post("/auth/login", data={"email": "cookie@example.com", "password": "password12345"}, follow_redirects=False)
    assert login_ui.status_code in (200, 302)
    resp = client.get("/passenger/dashboard")
    assert resp.status_code == 200


def test_verification_url_must_be_https(app, monkeypatch):
    monkeypatch.setattr(ba, "BETTER_AUTH_VERIFICATION_URL", "http://evil.example.test/verify")
    assert ba.verify_better_auth_token("tok") is None


def test_neon_config_engine_options(monkeypatch):
    monkeypatch.setenv("NEON_DATABASE_URL", "postgresql+psycopg://user:pw@host/db?sslmode=require")
    import importlib
    import config as cfg
    importlib.reload(cfg)
    assert cfg.Config.SQLALCHEMY_ENGINE_OPTIONS.get("pool_size") == 5
    monkeypatch.delenv("NEON_DATABASE_URL", raising=False)
    importlib.reload(cfg)
