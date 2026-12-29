import base64
import hashlib
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

from sqlalchemy import select

from app.core.security import hash_token
from app.models.token import EmailVerificationToken, PasswordResetToken, RefreshToken
from app.models.user import User
from app.services.email_service import EmailService
from app.tests.conftest import register_and_verify_user


def test_registration_validation_and_argon2_hashing(client, test_db, sent_emails):
    # Weak password rejected
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alice",
            "email": "alice@example.com",
            "password": "weak",
            "confirm_password": "weak",
        },
    )
    assert res.status_code == 422

    # Mismatched passwords rejected
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alice",
            "email": "alice@example.com",
            "password": "StrongPass1!",
            "confirm_password": "DifferentPass1!",
        },
    )
    assert res.status_code == 422

    # Valid registration with mixed-case email
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alice Wonder",
            "email": "  Alice@Example.COM ",
            "password": "StrongPass1!",
            "confirm_password": "StrongPass1!",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["user"]["email"] == "alice@example.com"
    assert data["user"]["is_verified"] is False
    assert "password" not in data["user"]
    assert "password_hash" not in data["user"]

    # Password stored as Argon2id hash and verification token stored hashed
    db = test_db()
    user = db.execute(select(User).where(User.email == "alice@example.com")).scalar_one()
    assert user.password_hash.startswith("$argon2id$")
    assert "StrongPass1!" not in user.password_hash
    raw_verify_token = sent_emails[-1]["token"]
    token_row = db.execute(select(EmailVerificationToken).where(EmailVerificationToken.user_id == user.id)).scalar_one()
    assert token_row.token_hash == hash_token(raw_verify_token)
    assert token_row.token_hash != raw_verify_token
    db.close()

    # Duplicate email (case-insensitive) rejected
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alice 2",
            "email": "alice@example.com",
            "password": "StrongPass1!",
            "confirm_password": "StrongPass1!",
        },
    )
    assert dup.status_code == 409


def test_email_verification_and_login_enforcement(client, test_db, sent_emails):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Bob Builder",
            "email": "bob@example.com",
            "password": "StrongPass1!",
            "confirm_password": "StrongPass1!",
        },
    )
    assert res.status_code == 201
    raw_token = sent_emails[-1]["token"]

    # Unverified user blocked from logging in
    login_unverified = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "StrongPass1!"},
    )
    assert login_unverified.status_code == 403
    assert "verify" in login_unverified.json()["detail"].lower()

    # Invalid token rejected
    bad_verify = client.post("/api/v1/auth/verify-email", json={"token": "x" * 32})
    assert bad_verify.status_code == 400

    # Valid verification succeeds
    good_verify = client.post("/api/v1/auth/verify-email", json={"token": raw_token})
    assert good_verify.status_code == 200

    # Reusing already-used token rejected
    reuse_verify = client.post("/api/v1/auth/verify-email", json={"token": raw_token})
    assert reuse_verify.status_code == 400
    assert "already been used" in reuse_verify.json()["detail"].lower()

    # Login now succeeds with normalized email
    login_ok = client.post(
        "/api/v1/auth/login",
        json={"email": "BOB@example.com", "password": "StrongPass1!"},
    )
    assert login_ok.status_code == 200
    assert login_ok.json()["user"]["is_verified"] is True


def test_expired_verification_token_and_resend(client, test_db, sent_emails, monkeypatch):
    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Carol",
            "email": "carol@example.com",
            "password": "StrongPass1!",
            "confirm_password": "StrongPass1!",
        },
    )
    old_token = sent_emails[-1]["token"]

    # Force expiration in DB
    db = test_db()
    row = db.execute(select(EmailVerificationToken)).scalar_one()
    row.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
    row.created_at = datetime.now(timezone.utc) - timedelta(hours=2)
    db.commit()
    db.close()

    expired_res = client.post("/api/v1/auth/verify-email", json={"token": old_token})
    assert expired_res.status_code == 400
    assert "expired" in expired_res.json()["detail"].lower()

    # Resend generates a fresh working token
    resend_res = client.post("/api/v1/auth/resend-verification", json={"email": "carol@example.com"})
    assert resend_res.status_code == 200
    new_token = sent_emails[-1]["token"]
    assert new_token != old_token
    assert client.post("/api/v1/auth/verify-email", json={"token": new_token}).status_code == 200

    # Unknown email returns generic 200 (no enumeration)
    unknown_res = client.post("/api/v1/auth/resend-verification", json={"email": "ghost@example.com"})
    assert unknown_res.status_code == 200


def test_refresh_token_rotation_reuse_detection_and_logout(client, test_db, sent_emails):
    auth = register_and_verify_user(client, sent_emails, email="rot@example.com")
    refresh_1 = auth["refresh"]
    access_1 = auth["access"]

    # DB stores only hash
    db = test_db()
    rt_row = db.execute(select(RefreshToken)).scalar_one()
    assert rt_row.token_hash == hash_token(refresh_1)
    assert rt_row.token_hash != refresh_1
    db.close()

    # Rotate once
    r1 = client.post("/api/v1/auth/token/refresh", json={"refresh": refresh_1})
    assert r1.status_code == 200
    refresh_2 = r1.json()["refresh"]
    assert refresh_2 != refresh_1

    # Replaying revoked refresh_1 triggers family revocation -> refresh_2 becomes revoked too
    replay = client.post("/api/v1/auth/token/refresh", json={"refresh": refresh_1})
    assert replay.status_code == 401
    after_replay = client.post("/api/v1/auth/token/refresh", json={"refresh": refresh_2})
    assert after_replay.status_code == 401

    # Logout revokes refresh token
    auth2 = client.post("/api/v1/auth/login", json={"email": "rot@example.com", "password": "StrongPass1!"}).json()
    logout_res = client.post("/api/v1/auth/logout", json={"refresh_token": auth2["refresh"]})
    assert logout_res.status_code == 200
    assert client.post("/api/v1/auth/token/refresh", json={"refresh": auth2["refresh"]}).status_code == 401

    # Access token still works on profile
    assert client.get("/api/v1/users/profile", headers={"Authorization": f"Bearer {access_1}"}).status_code == 200


def test_forgot_and_reset_password_revokes_sessions(client, test_db, sent_emails):
    auth = register_and_verify_user(client, sent_emails, email="reset@example.com")
    old_refresh = auth["refresh"]

    # Generic response for unknown email
    assert client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"}).status_code == 200

    # Request reset for real user
    res = client.post("/api/v1/auth/forgot-password", json={"email": "reset@example.com"})
    assert res.status_code == 200
    reset_token = sent_emails[-1]["token"]
    assert reset_token

    # Reset token stored hashed
    db = test_db()
    pr = db.execute(select(PasswordResetToken)).scalar_one()
    assert pr.token_hash == hash_token(reset_token)
    db.close()

    # Execute reset
    reset_res = client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": reset_token,
            "new_password": "NewStrongPassword2!",
            "confirm_password": "NewStrongPassword2!",
        },
    )
    assert reset_res.status_code == 200

    # Reusing reset token fails
    assert client.post(
        "/api/v1/auth/reset-password",
        json={
            "token": reset_token,
            "new_password": "AnotherPassword3!",
            "confirm_password": "AnotherPassword3!",
        },
    ).status_code == 400

    # Old refresh token revoked
    assert client.post("/api/v1/auth/token/refresh", json={"refresh": old_refresh}).status_code == 401

    # Old password fails, new password works
    assert client.post("/api/v1/auth/login", json={"email": "reset@example.com", "password": "StrongPass1!"}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "reset@example.com", "password": "NewStrongPassword2!"}).status_code == 200


def test_legacy_django_pbkdf2_password_upgrades_to_argon2id(client, test_db, sent_emails):
    salt = "legacySalt123"
    iterations = 260000
    plain = "LegacyPass1!"
    dk = hashlib.pbkdf2_hmac("sha256", plain.encode(), salt.encode(), iterations)
    django_hash = f"pbkdf2_sha256${iterations}${salt}${base64.b64encode(dk).decode()}"

    db = test_db()
    user = User(
        email="legacy@example.com",
        full_name="Legacy User",
        password_hash=django_hash,
        is_active=True,
        is_verified=True,
    )
    db.add(user)
    db.commit()
    db.close()

    res = client.post("/api/v1/auth/login", json={"email": "legacy@example.com", "password": plain})
    assert res.status_code == 200

    db = test_db()
    upgraded = db.execute(select(User).where(User.email == "legacy@example.com")).scalar_one()
    assert upgraded.password_hash.startswith("$argon2id$")
    db.close()


def test_email_service_resend_and_smtp_providers(monkeypatch):
    from app.core.config import settings

    # Mock Resend provider
    monkeypatch.setattr(settings, "email_provider", "resend")
    monkeypatch.setattr(settings, "resend_api_key", "re_test_key")
    mock_response = MagicMock(status_code=200, text='{"id":"msg_1"}')
    mock_client = MagicMock()
    mock_client.__enter__.return_value.post.return_value = mock_response
    monkeypatch.setattr("app.services.email_service.httpx.Client", lambda **kwargs: mock_client)

    svc = EmailService()
    svc.send_verification_email("u@example.com", "U", "tok_abc")
    assert mock_client.__enter__.return_value.post.called
    call_kwargs = mock_client.__enter__.return_value.post.call_args
    assert call_kwargs[0][0] == "https://api.resend.com/emails"
    assert call_kwargs[1]["json"]["to"] == ["u@example.com"]
