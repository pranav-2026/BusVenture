from types import SimpleNamespace
import sys

from app.extensions import db
from app.models import User


class FakeAuth:
    def __init__(self, uid="supabase-test-uid"):
        self.uid = uid
        self.sent = []

    def sign_in_with_otp(self, payload):
        self.sent.append(payload)

    def verify_otp(self, payload):
        if payload.get("token") != "123456":
            raise ValueError("invalid code")
        return SimpleNamespace(user=SimpleNamespace(id=self.uid, email=payload["email"]))


def setup_fake(app, monkeypatch, uid="supabase-test-uid"):
    auth = FakeAuth(uid)
    monkeypatch.setitem(sys.modules, "supabase", SimpleNamespace(
        create_client=lambda url, key: SimpleNamespace(auth=auth)))
    app.config.update(AUTH_MODE="supabase_otp", SUPABASE_URL="https://test.supabase.co",
                      SUPABASE_PUBLISHABLE_KEY="test-publishable-key")
    return auth


def test_otp_links_existing_admin_without_changing_id_or_role(app, client, monkeypatch):
    setup_fake(app, monkeypatch)
    user = User(name="Existing Admin", email="admin@example.test", role="admin", status="active")
    user.set_password("LegacyHashIsPreserved123!")
    db.session.add(user)
    db.session.commit()
    original_id, original_hash = user.id, user.password_hash
    assert client.post("/auth/send-otp", data={"email": user.email, "intent": "login"}).status_code == 200
    assert client.post("/auth/verify-otp", data={"token": "123456"}).status_code == 302
    saved = User.query.filter_by(email=user.email).one()
    assert saved.id == original_id and saved.role == "admin" and saved.status == "active"
    assert saved.password_hash == original_hash and saved.supabase_uid == "supabase-test-uid"


def test_otp_registration_keeps_new_operator_pending(app, client, monkeypatch):
    setup_fake(app, monkeypatch, uid="new-operator-uid")
    sent = client.post("/auth/send-otp", data={
        "email": "operator@example.test", "intent": "register", "name": "New Operator",
        "phone": "9876543210", "role": "operator"})
    assert sent.status_code == 200
    assert client.post("/auth/verify-otp", data={"token": "123456"}).status_code == 302
    operator = User.query.filter_by(email="operator@example.test").one()
    assert operator.role == "operator" and operator.status == "pending"
    assert operator.supabase_uid == "new-operator-uid"


def test_unknown_email_cannot_create_local_account_from_login(app, client, monkeypatch):
    auth = setup_fake(app, monkeypatch)
    assert client.post("/auth/send-otp", data={
        "email": "unknown@example.test", "intent": "login"}).status_code == 302
    assert auth.sent == []
    assert User.query.filter_by(email="unknown@example.test").first() is None


def test_invalid_otp_does_not_link_existing_user(app, client, monkeypatch):
    setup_fake(app, monkeypatch)
    user = User(name="Passenger", email="otp@example.test", role="passenger")
    user.set_password("LegacyPassword123!")
    db.session.add(user)
    db.session.commit()
    client.post("/auth/send-otp", data={"email": user.email, "intent": "login"})
    assert client.post("/auth/verify-otp", data={"token": "000000"}).status_code == 400
    db.session.refresh(user)
    assert user.supabase_uid is None
