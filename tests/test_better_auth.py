import time

import jwt as pyjwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

import app.better_auth as ba

ISSUER = "https://auth.example.test"
AUDIENCE = "https://auth.example.test"


@pytest.fixture()
def signing_setup(monkeypatch):
    """Generate an RSA keypair; serve its public JWK via a fake JWKS client."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    from jwt.algorithms import RSAAlgorithm
    from jwt.api_jwk import PyJWK

    jwk_dict = RSAAlgorithm.to_jwk(private_key.public_key(), as_dict=True)
    jwk = PyJWK(jwk_dict)

    class _FakeClient:
        def __init__(self, *a, **kw):
            pass

        def get_signing_key_from_jwt(self, token):
            return jwk

    monkeypatch.setattr(ba, "BETTER_AUTH_JWKS_URL", "https://auth.example.test/api/auth/jwks")
    monkeypatch.setattr(ba, "BETTER_AUTH_ISSUER", ISSUER)
    monkeypatch.setattr(ba, "BETTER_AUTH_AUDIENCE", AUDIENCE)
    monkeypatch.setattr(ba, "BETTER_AUTH_JWT_ALGORITHM", "RS256")
    monkeypatch.setattr(pyjwt, "PyJWKClient", _FakeClient)
    ba._JWKS_CLIENTS.clear()
    return private_key


def _token(private_key, **claims):
    payload = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "exp": int(time.time()) + 900,
        "sub": "ba-user-1",
        "email": claims.pop("email", "prov@example.com"),
        "email_verified": claims.pop("email_verified", True),
        "name": claims.pop("name", "Via Provider"),
    }
    payload.update(claims)
    return pyjwt.encode(payload, private_key, algorithm="RS256")


def test_bearer_login_succeeds_and_role_is_not_trusted(app, client, signing_setup):
    tok = _token(signing_setup, role="admin", status="suspended")
    try:
        resp = client.get("/passenger/dashboard", headers={"Authorization": f"Bearer {tok}"})
    except Exception as e:
        raise AssertionError(f"client.get() raised {type(e).__name__}: {e}") from None
    assert resp.status_code in (200, 302), f"expected 200/302, got {resp.status_code}"
    from app.models import User

    user = User.query.filter_by(email="prov@example.com").first()
    assert user is not None, "expected user to exist in the database"
    assert user.role == "passenger", f"expected passenger role, got {user.role}"
    assert user.status == "active", f"expected active status, got {user.status}"


def test_unverified_email_rejected(app, client, signing_setup):
    tok = _token(signing_setup, email="unverified@example.com", email_verified=False)
    resp = client.get("/passenger/dashboard", headers={"Authorization": f"Bearer {tok}"})
    assert resp.status_code in (401, 302)
    from app.models import User

    assert User.query.filter_by(email="unverified@example.com").first() is None


def test_expired_token_rejected(app, client, signing_setup):
    tok = pyjwt.encode(
        {"iss": ISSUER, "aud": AUDIENCE, "exp": int(time.time()) - 10,
         "email": "old@example.com", "email_verified": True},
        signing_setup, algorithm="RS256",
    )
    resp = client.get("/passenger/dashboard", headers={"Authorization": f"Bearer {tok}"})
    assert resp.status_code in (401, 302)
    from app.models import User

    assert User.query.filter_by(email="old@example.com").first() is None


def test_no_duplicate_verification_per_request(app, client, signing_setup, monkeypatch):
    calls = {"count": 0}
    orig = ba._decode_jwt

    def counting(token):
        calls["count"] += 1
        return orig(token)

    monkeypatch.setattr(ba, "_decode_jwt", counting)

    @app.route("/_ba_probe")
    @ba.better_auth_required
    def probe():
        return "ok"

    tok = _token(signing_setup)
    resp = client.get("/_ba_probe", headers={"Authorization": f"Bearer {tok}"})
    assert resp.status_code == 200
    assert calls["count"] == 1


def test_cookie_session_preserved_without_bearer(app, client):
    from app.models import User
    from app.extensions import db

    user = User(name="Cookie User", email="cookie@example.com", role="passenger", status="active")
    user.set_password("password12345")
    db.session.add(user)
    db.session.commit()
    login_ui = client.post(
        "/auth/login",
        data={"email": "cookie@example.com", "password": "password12345"},
        follow_redirects=False,
    )
    assert login_ui.status_code in (200, 302)
    resp = client.get("/passenger/dashboard")
    assert resp.status_code == 200


def test_verification_fails_closed_when_unconfigured(app, monkeypatch):
    monkeypatch.setattr(ba, "BETTER_AUTH_JWKS_URL", "")
    monkeypatch.setattr(ba, "BETTER_AUTH_ISSUER", "")
    monkeypatch.setattr(ba, "BETTER_AUTH_AUDIENCE", "")
    assert ba.verify_better_auth_token("any.token.here") is None


def test_jwks_url_must_be_https(app, monkeypatch):
    monkeypatch.setattr(ba, "BETTER_AUTH_JWKS_URL", "http://evil.example.test/jwks")
    monkeypatch.setattr(ba, "BETTER_AUTH_ISSUER", ISSUER)
    monkeypatch.setattr(ba, "BETTER_AUTH_AUDIENCE", AUDIENCE)
    assert ba._decode_jwt("a.b.c") is None


def test_neon_config_engine_options(monkeypatch):
    monkeypatch.setenv("NEON_DATABASE_URL", "postgresql+psycopg://user:pw@host/db?sslmode=require")
    import importlib

    import config as cfg

    importlib.reload(cfg)
    assert cfg.Config.SQLALCHEMY_ENGINE_OPTIONS.get("pool_size") == 5
    monkeypatch.delenv("NEON_DATABASE_URL", raising=False)
    importlib.reload(cfg)


def _serve_jwks(jwks_doc):
    import json
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps(jwks_doc).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{server.server_address[1]}/api/auth/jwks"


def test_real_http_jwks_retrieval_and_kid_selection(app, client, monkeypatch):
    """Exercise actual JWKS HTTP retrieval and kid-based key selection."""
    import json as _json  # noqa: F401 (used via globals in _serve_jwks)

    from jwt.algorithms import RSAAlgorithm

    key_a = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    key_b = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk_a = RSAAlgorithm.to_jwk(key_a.public_key(), as_dict=True); jwk_a["kid"] = "kid-a"
    jwk_b = RSAAlgorithm.to_jwk(key_b.public_key(), as_dict=True); jwk_b["kid"] = "kid-b"
    server, jwks_url = _serve_jwks({"keys": [jwk_b, jwk_a]})  # wrong order on purpose
    try:
        monkeypatch.setattr(ba, "BETTER_AUTH_JWKS_URL", jwks_url)
        monkeypatch.setattr(ba, "BETTER_AUTH_ISSUER", ISSUER)
        monkeypatch.setattr(ba, "BETTER_AUTH_AUDIENCE", AUDIENCE)
        monkeypatch.setattr(ba, "BETTER_AUTH_JWT_ALGORITHM", "RS256")
        tok = pyjwt.encode(
            {"iss": ISSUER, "aud": AUDIENCE, "exp": int(time.time()) + 900,
             "sub": "ba-http-1", "email": "httpjwks@example.com", "email_verified": True,
             "name": "HTTP JWKS"},
            key_a, algorithm="RS256", headers={"kid": "kid-a"},
        )
        resp = client.get("/passenger/dashboard", headers={"Authorization": f"Bearer {tok}"})
        assert resp.status_code in (200, 302)
        from app.models import User
        user = User.query.filter_by(email="httpjwks@example.com").first()
        assert user is not None and user.external_subject == "ba-http-1"
    finally:
        server.shutdown()


def test_second_provider_account_cannot_link_same_email(app, client, signing_setup):
    tok1 = _token(signing_setup, email="shared@example.com")
    client.get("/passenger/dashboard", headers={"Authorization": f"Bearer {tok1}"})
    tok2 = pyjwt.encode(
        {"iss": ISSUER, "aud": AUDIENCE, "exp": int(time.time()) + 900,
         "sub": "different-subject", "email": "shared@example.com", "email_verified": True},
        signing_setup, algorithm="RS256",
    )
    assert ba.verify_better_auth_token(tok2) is None


@pytest.mark.parametrize("url,expected", [
    ("https://auth.example.com/api/auth/jwks", True),
    ("https://localhost:8443/jwks", True),
    ("http://localhost:3000/api/auth/jwks", True),
    ("http://127.0.0.1:3000/jwks", True),
    ("http://[::1]:3000/jwks", True),
    ("http://localhost.attacker.example/jwks", False),
    ("http://127.0.0.1.attacker.example/jwks", False),
    ("http://evilocalhost.example/jwks", False),
    ("http://auth.example.com/jwks", False),
    ("", False),
    ("ftp://localhost/jwks", False),
])
def test_https_required_parsing(url, expected):
    assert ba._https_required(url) is expected


def test_email_verified_string_rejected(app, client, signing_setup):
    tok = _token(signing_setup, email="strfalse@example.com", email_verified="false")
    resp = client.get("/passenger/dashboard", headers={"Authorization": f"Bearer {tok}"})
    assert resp.status_code in (401, 302)
    from app.models import User
    assert User.query.filter_by(email="strfalse@example.com").first() is None


def test_upgrade_schema_idempotent_and_unique_index(app):
    from sqlalchemy import text
    from app.extensions import db

    # Simulate an existing database where the index was never created.
    db.session.execute(text('DROP INDEX IF EXISTS uq_user_external_subject'))
    db.session.commit()
    runner = app.test_cli_runner()
    first = runner.invoke(args=["upgrade-schema"])
    assert first.exit_code == 0, first.output
    second = runner.invoke(args=["upgrade-schema"])
    assert second.exit_code == 0, second.output

    # Portable assertion via SQLAlchemy inspector (works on SQLite/PostgreSQL):
    # the migration must have created a UNIQUE index with this exact name.
    from sqlalchemy import inspect as sa_inspect

    indexes = sa_inspect(db.engine).get_indexes("user")
    idx = next((i for i in indexes if i["name"] == "uq_user_external_subject"), None)
    assert idx is not None, f"migration index missing; found: {[i['name'] for i in indexes]}"
    assert idx["unique"] in (True, 1)  # SQLite inspector returns 1
    assert idx["column_names"] == ["external_subject"]
    from app.models import User
    u1 = User(name="One", email="dup1@example.com", role="passenger", status="active",
              password_hash="x", external_subject="same-subject")
    u2 = User(name="Two", email="dup2@example.com", role="passenger", status="active",
              password_hash="x", external_subject="same-subject")
    db.session.add(u1)
    db.session.commit()
    db.session.add(u2)
    with pytest.raises(Exception):
        db.session.commit()
    db.session.rollback()


def test_local_account_not_silently_linked_by_email(app, client, signing_setup):
    """A pre-existing local password account must not be auto-linked by email.

    Regression: provider-verified email alone is insufficient to merge a
    local account; explicit linking is required (not yet implemented).
    """
    from app.extensions import db
    from app.models import User

    local = User(name="Local User", email="localonly@example.com",
                 role="passenger", status="active")
    local.set_password("password12345")
    db.session.add(local)
    db.session.commit()
    local_id = local.id

    tok = _token(signing_setup, email="localonly@example.com")
    resp = client.get("/passenger/dashboard", headers={"Authorization": f"Bearer {tok}"})
    assert resp.status_code in (401, 302)
    db.session.expire_all()
    refreshed = db.session.get(User, local_id)
    assert refreshed.external_subject is None  # not linked


def _login_cookie(client, email="session@example.com"):
    from app.extensions import db
    from app.models import User

    user = User.query.filter_by(email=email).first()
    if not user:
        user = User(name="Session User", email=email, role="passenger", status="active")
        user.set_password("password12345")
        db.session.add(user)
        db.session.commit()
    client.post("/auth/login", data={"email": email, "password": "password12345"},
                follow_redirects=False)
    return user


def test_cookie_session_survives_invalid_bearer(app, client):
    _login_cookie(client)
    resp = client.get("/passenger/dashboard", headers={"Authorization": "Bearer garbage.token.here"})
    assert resp.status_code == 200


def test_cookie_session_not_replaced_by_other_user_bearer(app, client, signing_setup):
    from flask_login import current_user

    @app.route("/_ba_whoami")
    def whoami():
        return current_user.email if current_user.is_authenticated else "anon"

    _login_cookie(client)

    tok = _token(signing_setup, email="other@example.com")
    resp = client.get("/_ba_whoami", headers={"Authorization": f"Bearer {tok}"})
    assert resp.data.decode() == "session@example.com"


def test_anonymous_invalid_bearer_stays_anonymous(app, client):
    resp = client.get("/passenger/dashboard", headers={"Authorization": "Bearer nope"})
    assert resp.status_code in (401, 302)


def test_anonymous_valid_bearer_authenticates(app, client, signing_setup):
    tok = _token(signing_setup, email="fresh@example.com")
    resp = client.get("/passenger/dashboard", headers={"Authorization": f"Bearer {tok}"})
    assert resp.status_code in (200, 302)
    from app.models import User
    assert User.query.filter_by(email="fresh@example.com").first() is not None


def test_bearer_auth_does_not_persist_as_cookie_session(app, client, signing_setup):
    """A Bearer-authenticated request must not mint a persistent login
    session: no _user_id may be written to the Flask session cookie
    (otherwise a 15-minute JWT would become a browser-session login)."""
    tok = _token(signing_setup, email="nopersist@example.com")
    first = client.get("/passenger/dashboard", headers={"Authorization": f"Bearer {tok}"})
    assert first.status_code in (200, 302)
    with client.session_transaction() as sess:
        assert "_user_id" not in sess
    assert client.get_cookie("remember_token") is None


def test_www_authenticate_header_on_401(app, client):
    @app.route("/_ba_locked")
    @ba.better_auth_required
    def locked():
        return "secret"

    resp = client.get("/_ba_locked")
    assert resp.status_code == 401
    assert resp.headers.get("WWW-Authenticate") == "Bearer"


def test_provisioning_idempotent_repeat_login(app, client, signing_setup):
    """Repeat apple-to-logins with same subject must yield exactly one user."""
    tok = _token(signing_setup, email="twice@example.com")
    r1 = client.get("/passenger/dashboard", headers={"Authorization": f"Bearer {tok}"})
    assert r1.status_code in (200, 302)
    r2 = client.get("/passenger/dashboard", headers={"Authorization": f"Bearer {tok}"})
    assert r2.status_code in (200, 302)
    from app.models import User
    matches = User.query.filter_by(email="twice@example.com").all()
    assert len(matches) == 1


def test_unique_violation_detection_psycopg_sqlstate():
    from sqlalchemy.exc import IntegrityError as SAIntegrityError

    class _FakePgOrig(Exception):
        sqlstate = "23505"

    assert ba._is_unique_violation(SAIntegrityError("INSERT", {}, _FakePgOrig("dup key"))) is True

    class _FakeOther(Exception):
        sqlstate = "22001"

    assert ba._is_unique_violation(SAIntegrityError("INSERT", {}, _FakeOther("too long"))) is False


def test_anonymous_user_safe_id(app, client):
    from app.extensions import login_manager

    anon = login_manager.anonymous_user()
    assert anon.is_authenticated is False
    assert anon.id is None
    assert anon.get_id() is None


def test_env_read_at_call_time_not_import_time(app, client, monkeypatch):
    """Env vars set after import must be honored (no import-time freeze)."""
    monkeypatch.setattr(ba, "BETTER_AUTH_JWKS_URL", "")
    monkeypatch.setenv("BETTER_AUTH_JWKS_URL", "https://late.example.test/jwks")
    assert ba._ba_env("BETTER_AUTH_JWKS_URL") == "https://late.example.test/jwks"
    # And with nothing set anywhere, fails closed to empty.
    monkeypatch.delenv("BETTER_AUTH_JWKS_URL", raising=False)
    assert ba._ba_env("BETTER_AUTH_JWKS_URL") == ""


def test_verified_email_change_adopted(app, client, signing_setup):
    tok1 = _token(signing_setup, email="before@example.com")
    client.get("/passenger/dashboard", headers={"Authorization": f"Bearer {tok1}"})
    tok2 = _token(signing_setup, email="after@example.com")  # same sub (ba-user-1)
    # NOTE: HTTP-level re-verification in the same test would be masked by the
    # preserved app context (g._login_user); exercise verification directly.
    user = ba.verify_better_auth_token(tok2)
    assert user is not None and user.email == "after@example.com"
    from app.models import User
    assert User.query.filter_by(email="after@example.com").first() is not None
    assert User.query.filter_by(email="before@example.com").first() is None


def test_email_change_conflict_rejected(app, client, signing_setup):
    from app.extensions import db
    from app.models import User

    other = User(name="Other", email="taken@example.com", role="passenger", status="active")
    other.set_password("password12345")
    db.session.add(other)
    db.session.commit()
    tok1 = _token(signing_setup, email="mine@example.com")
    client.get("/passenger/dashboard", headers={"Authorization": f"Bearer {tok1}"})
    tok2 = _token(signing_setup, email="taken@example.com")
    assert ba.verify_better_auth_token(tok2) is None


def test_ba_env_empty_env_var_wins(monkeypatch):
    monkeypatch.setattr(ba, "BETTER_AUTH_JWKS_URL", "https://module.example.test/jwks")
    monkeypatch.setenv("BETTER_AUTH_JWKS_URL", "")
    assert ba._ba_env("BETTER_AUTH_JWKS_URL") == ""
