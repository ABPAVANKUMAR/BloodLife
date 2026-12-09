import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Ensure backend root is on sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app, create_tables, migrate_database_schema
from app.api.auth import forgot_password
from app.core.config import settings
from app.core.rate_limiter import RateLimiterMiddleware
from app.db.database import SessionLocal
from app.models.user import User
from app.schemas.auth import ForgotPasswordRequest

create_tables()
migrate_database_schema()

@pytest.fixture(autouse=True)
def reset_rate_limiter():
    RateLimiterMiddleware.reset()


@pytest.fixture
def verification_mail(monkeypatch):
    sent = {}

    def capture(to_email, _name, token):
        sent[to_email] = token
        return {"delivered": True, "mode": "test"}

    monkeypatch.setattr("app.api.auth.send_verification_email", capture)
    monkeypatch.setattr("app.api.auth.domain_can_receive_email", lambda _email: True)
    return sent


def test_registration_does_not_expose_verification_token(verification_mail):
    """Requirement 1 & 2: No verification token exposed in registration response or UI message."""
    with TestClient(app) as client:
        unique_id = uuid.uuid4().hex[:8]
        reg_email = f"test_donor_{unique_id}@example.com"
        reg_payload = {
            "full_name": f"Donor {unique_id}",
            "email": reg_email,
            "password": "SecurePassword123!",
            "role": "donor"
        }
        res = client.post("/api/auth/register", json=reg_payload)
        assert res.status_code == 201, f"Registration failed: {res.text}"
        data = res.json()

        # 1. Ensure user is unverified initially
        assert data["email"] == reg_email
        assert data["is_verified"] is False

        # 2. Assert no verification_token or raw token field is returned in the API response
        assert "verification_token" not in data
        assert "token" not in data

        # 3. Assert string representation does not leak any testing token
        response_str = str(data)
        assert "Testing token:" not in response_str
        assert "testing token" not in response_str.lower()

        # 4. Verify token exists in database with a 1-hour expiry
        db = SessionLocal()
        db_user = db.query(User).filter(User.email == reg_email).first()
        assert db_user is not None
        assert db_user.verification_token is not None
        assert len(db_user.verification_token) == 64
        assert db_user.verification_token != verification_mail[reg_email]
        assert db_user.verification_token_expires_at is not None

        # Expiry should be ~1 hour in the future (between 50 and 65 minutes from now)
        expires_at = db_user.verification_token_expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        time_diff = (expires_at - now).total_seconds()
        assert 3000 < time_diff < 3700, f"Expiry diff was {time_diff}s, expected ~3600s"
        db.close()


def test_email_verification_success_flow(verification_mail):
    """Requirement 5, 8, 9: Valid token successfully verifies user and clears token."""
    with TestClient(app) as client:
        unique_id = uuid.uuid4().hex[:8]
        reg_email = f"verify_flow_{unique_id}@example.com"
        client.post("/api/auth/register", json={
            "full_name": f"Flow Donor {unique_id}",
            "email": reg_email,
            "password": "SecurePassword123!",
            "role": "donor"
        })

        db = SessionLocal()
        db_user = db.query(User).filter(User.email == reg_email).first()
        token = verification_mail[reg_email]
        db.close()

        # Call verification endpoint
        res = client.get(f"/api/auth/verify-email?token={token}")
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True
        assert "successfully verified" in data["message"].lower()

        # Verify in DB: is_verified is True, verification_token is None
        db = SessionLocal()
        db_user = db.query(User).filter(User.email == reg_email).first()
        assert db_user.is_verified is True
        assert db_user.email_verification_status == "VERIFIED"
        assert db_user.email_verified_at is not None
        assert db_user.verification_token is None
        assert db_user.verification_token_expires_at is None
        db.close()


def test_verify_email_already_verified(verification_mail):
    """Requirement 8: Clear message when account is already verified."""
    with TestClient(app) as client:
        unique_id = uuid.uuid4().hex[:8]
        reg_email = f"already_ver_{unique_id}@example.com"
        client.post("/api/auth/register", json={
            "full_name": f"Already Ver {unique_id}",
            "email": reg_email,
            "password": "SecurePassword123!",
            "role": "donor"
        })

        db = SessionLocal()
        db_user = db.query(User).filter(User.email == reg_email).first()
        token = verification_mail[reg_email]
        # Simulate active token on already verified user
        db_user.is_verified = True
        db.commit()
        db.close()

        res = client.get(f"/api/auth/verify-email?token={token}")
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True
        assert "already verified" in data["message"].lower()


def test_verify_email_invalid_token():
    """Requirement 8 & 9: Clear message for invalid or consumed token."""
    with TestClient(app) as client:
        # 1. Non-existent token
        res = client.get("/api/auth/verify-email?token=invalid_non_existent_token_12345")
        assert res.status_code == 400
        assert "invalid or has already been used" in res.json()["detail"].lower()

        # 2. Empty or whitespace token
        res = client.get("/api/auth/verify-email?token=   ")
        assert res.status_code == 400
        assert "no verification token was provided" in res.json()["detail"].lower()


def test_verify_email_expired_token(verification_mail):
    """Requirement 6 & 8: Token expires in 1 hour; expired token rejected with clear message."""
    with TestClient(app) as client:
        unique_id = uuid.uuid4().hex[:8]
        reg_email = f"expired_test_{unique_id}@example.com"
        client.post("/api/auth/register", json={
            "full_name": f"Expired {unique_id}",
            "email": reg_email,
            "password": "SecurePassword123!",
            "role": "donor"
        })

        db = SessionLocal()
        db_user = db.query(User).filter(User.email == reg_email).first()
        token = verification_mail[reg_email]
        # Set expiry to 10 minutes ago
        db_user.verification_token_expires_at = datetime.now(timezone.utc) - timedelta(minutes=10)
        db.commit()
        db.close()

        res = client.get(f"/api/auth/verify-email?token={token}")
        assert res.status_code == 400
        detail = res.json()["detail"].lower()
        assert "expired" in detail
        assert "1 hour" in detail


def test_verification_token_without_expiry_is_rejected(verification_mail):
    with TestClient(app) as client:
        email = f"missing_expiry_{uuid.uuid4().hex[:8]}@example.com"
        client.post("/api/auth/register", json={
            "full_name": "Missing Expiry",
            "email": email,
            "password": "SecurePassword123!",
            "role": "requester",
        })
        db = SessionLocal()
        user = db.query(User).filter(User.email == email).first()
        user.verification_token_expires_at = None
        db.commit()
        db.close()

        response = client.get(
            f"/api/auth/verify-email?token={verification_mail[email]}"
        )
        assert response.status_code == 400
        assert "expired" in response.json()["detail"].lower()


def test_resend_verification_cooldown_and_rate_limit(verification_mail):
    """Requirement 7: Resend verification enforces 60-second cooldown and rate limiting."""
    with TestClient(app) as client:
        unique_id = uuid.uuid4().hex[:8]
        reg_email = f"resend_{unique_id}@example.com"
        password = "SecurePassword123!"
        client.post("/api/auth/register", json={
            "full_name": f"Resend User {unique_id}",
            "email": reg_email,
            "password": password,
            "role": "donor"
        })

        # Login to get JWT
        login_res = client.post("/api/auth/login", json={"email": reg_email, "password": password})
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Immediate resend should trigger 429 Too Many Requests (cooldown active)
        res = client.post("/api/auth/resend-verification", headers=headers)
        assert res.status_code == 429
        assert "retry-after" in res.headers
        assert "please wait" in res.json()["detail"].lower()

        # 2. Simulate cooldown elapsed (70 seconds ago)
        db = SessionLocal()
        db_user = db.query(User).filter(User.email == reg_email).first()
        db_user.verification_sent_at = datetime.now(timezone.utc) - timedelta(seconds=70)
        db.commit()
        db.close()

        # 3. Resend now succeeds without exposing tokens in the response
        res = client.post("/api/auth/resend-verification", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True
        assert "verification link has been sent" in data["message"].lower()
        assert "Testing token:" not in data["message"]

        # 4. If user is already verified, resend gracefully indicates that
        db = SessionLocal()
        db_user = db.query(User).filter(User.email == reg_email).first()
        db_user.is_verified = True
        db.commit()
        db.close()

        res = client.post("/api/auth/resend-verification", headers=headers)
        assert res.status_code == 200
        assert "already verified" in res.json()["message"].lower()


def test_dev_verify_mechanism_is_disabled(verification_mail):
    """Email ownership cannot be asserted through a development bypass."""
    with TestClient(app) as client:
        unique_id = uuid.uuid4().hex[:8]
        reg_email = f"dev_ver_{unique_id}@example.com"
        password = "SecurePassword123!"
        client.post("/api/auth/register", json={
            "full_name": f"Dev Ver {unique_id}",
            "email": reg_email,
            "password": password,
            "role": "donor"
        })

        login_res = client.post("/api/auth/login", json={"email": reg_email, "password": password})
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Development mode must still require the verification link.
        assert settings.ENVIRONMENT.lower() == "development"
        res = client.post("/api/auth/dev-verify", headers=headers)
        assert res.status_code == 403

        # The account remains unverified.
        db = SessionLocal()
        db_user = db.query(User).filter(User.email == reg_email).first()
        assert db_user.is_verified is False
        db.close()

        # The endpoint is blocked in every environment.
        old_env = settings.ENVIRONMENT
        try:
            settings.ENVIRONMENT = "production"
            res = client.post("/api/auth/dev-verify", headers=headers)
            assert res.status_code == 403
        finally:
            settings.ENVIRONMENT = old_env


def test_forgot_password_no_token_leak(verification_mail, monkeypatch):
    """Requirement 1 & 10: Forgot password response does not leak reset token or testing strings."""
    reset_emails = {}

    def capture_reset_email(to_email, _name, token):
        reset_emails[to_email] = token
        return {"delivered": True, "mode": "test"}

    monkeypatch.setattr("app.api.auth.send_password_reset_email", capture_reset_email)
    with TestClient(app) as client:
        unique_id = uuid.uuid4().hex[:8]
        reg_email = f"forgot_{unique_id}@example.com"
        client.post("/api/auth/register", json={
            "full_name": f"Forgot User {unique_id}",
            "email": reg_email,
            "password": "SecurePassword123!",
            "role": "donor"
        })

        res = client.post("/api/auth/forgot-password", json={"email": reg_email})
        assert res.status_code == 200
        data = res.json()
        assert "Testing token:" not in str(data)
        assert "token" not in data.get("message", "").lower() or "sent" in data.get("message", "").lower()
        db = SessionLocal()
        user = db.query(User).filter(User.email == reg_email).first()
        assert reset_emails[reg_email] == user.reset_token
        assert user.reset_token_expires_at is not None
        db.close()


def test_forgot_password_reports_missing_production_smtp(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "SMTP_HOST", None)
    monkeypatch.setattr(settings, "SMTP_USER", None)
    monkeypatch.setattr(settings, "SMTP_PASSWORD", None)

    db = SessionLocal()
    try:
        with pytest.raises(HTTPException) as exc_info:
            forgot_password(
                ForgotPasswordRequest(email="unknown@example.com"),
                db,
            )
    finally:
        db.close()

    assert exc_info.value.status_code == 503
    assert "SMTP is not configured" in exc_info.value.detail
    assert "token" not in exc_info.value.detail.lower()


def test_invalid_and_duplicate_registration(verification_mail):
    with TestClient(app) as client:
        invalid = client.post("/api/auth/register", json={
            "full_name": "Invalid Email",
            "email": "not-an-email",
            "password": "SecurePassword123!",
            "role": "requester",
        })
        assert invalid.status_code == 422

        payload = {
            "full_name": "Duplicate Test",
            "email": f"DUPLICATE_{uuid.uuid4().hex[:8]}@EXAMPLE.COM",
            "password": "SecurePassword123!",
            "role": "requester",
        }
        registered = client.post("/api/auth/register", json=payload)
        assert registered.status_code == 201
        normalized_email = payload["email"].lower()
        assert registered.json()["email"] == normalized_email
        duplicate = client.post("/api/auth/register", json=payload)
        assert duplicate.status_code == 409
        assert "already registered" not in duplicate.json()["detail"].lower()


def test_disposable_domain_is_a_risk_signal_not_an_automatic_block():
    from app.services.account_risk_service import assess_account_risk

    score, level, signals, review_status = assess_account_risk(
        "member@mailinator.com",
        verified=False,
    )
    assert score >= 20
    assert level == "MEDIUM_RISK"
    assert "disposable_email_domain" in signals
    assert review_status == "UNDER_ADMIN_REVIEW"


def test_repeated_registrations_trigger_review_without_automatic_suspension():
    from app.services.account_risk_service import assess_account_risk

    score, level, signals, review_status = assess_account_risk(
        "member@example.com",
        recent_same_fingerprint=3,
        verified=True,
        mail_domain_configured=True,
    )
    assert score == 20
    assert level == "MEDIUM_RISK"
    assert "multiple_recent_registrations_from_same_network" in signals
    assert review_status == "UNDER_ADMIN_REVIEW"


def test_unverified_donor_and_requester_workflows_are_restricted(verification_mail):
    with TestClient(app) as client:
        users = []
        for role in ("donor", "requester"):
            email = f"pending_{role}_{uuid.uuid4().hex[:8]}@example.com"
            client.post("/api/auth/register", json={
                "full_name": f"Pending {role}",
                "email": email,
                "password": "SecurePassword123!",
                "role": role,
            })
            login = client.post("/api/auth/login", json={
                "email": email,
                "password": "SecurePassword123!",
            })
            users.append((role, {"Authorization": f"Bearer {login.json()['access_token']}"}))

        donor_headers = next(headers for role, headers in users if role == "donor")
        requester_headers = next(headers for role, headers in users if role == "requester")
        donor_profile = client.post("/api/donors/me", headers=donor_headers, json={
            "blood_group": "O+",
            "city": "Bengaluru",
        })
        assert donor_profile.status_code == 403
        request = client.post("/api/requests", headers=requester_headers, json={
            "blood_group": "O+",
            "hospital_name": "City Hospital",
            "city": "Bengaluru",
        })
        assert request.status_code == 403
        accept = client.post(
            "/api/lifecycle/participations/1/accept",
            headers=donor_headers,
        )
        assert accept.status_code == 403


def test_admin_account_review_audits_each_decision(verification_mail, monkeypatch):
    monkeypatch.setattr(
        "app.api.admin.send_verification_email",
        lambda *_args: {"delivered": True, "mode": "test"},
    )
    with TestClient(app) as client:
        target_email = f"review_target_{uuid.uuid4().hex[:8]}@example.com"
        client.post("/api/auth/register", json={
            "full_name": "Review Target",
            "email": target_email,
            "password": "SecurePassword123!",
            "role": "requester",
        })
        admin_email = f"review_admin_{uuid.uuid4().hex[:8]}@example.com"
        client.post("/api/auth/register", json={
            "full_name": "Review Admin",
            "email": admin_email,
            "password": "SecurePassword123!",
            "role": "requester",
        })
        db = SessionLocal()
        target = db.query(User).filter(User.email == target_email).first()
        admin = db.query(User).filter(User.email == admin_email).first()
        target_id = target.id
        admin.role = "admin"
        db.commit()
        db.close()
        login = client.post("/api/auth/login", json={
            "email": admin_email,
            "password": "SecurePassword123!",
        })
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        requested = client.post(f"/api/admin/accounts/{target_id}/review", headers=headers, json={
            "action": "request_verification",
            "reason": "Please complete email verification",
        })
        assert requested.status_code == 200
        assert requested.json()["is_verified"] is False

        approve = client.post(f"/api/admin/accounts/{target_id}/review", headers=headers, json={
            "action": "approve",
            "reason": "Reviewed registration details",
        })
        assert approve.status_code == 200
        assert approve.json()["is_verified"] is False

        suspend = client.post(f"/api/admin/accounts/{target_id}/review", headers=headers, json={
            "action": "suspend",
            "reason": "Confirmed policy violation",
        })
        assert suspend.status_code == 200
        assert suspend.json()["is_active"] is False

        restore = client.post(f"/api/admin/accounts/{target_id}/review", headers=headers, json={
            "action": "restore",
            "reason": "Appeal reviewed and account restored",
        })
        assert restore.status_code == 200
        assert restore.json()["is_active"] is True

        audit = client.get(f"/api/admin/accounts/{target_id}/audit", headers=headers)
        assert audit.status_code == 200
        assert [entry["action"] for entry in audit.json()] == [
            "RESTORE",
            "SUSPEND",
            "APPROVE",
            "REQUEST_VERIFICATION",
        ]


def test_verification_endpoint_rate_limit():
    with TestClient(app) as client:
        for index in range(10):
            response = client.get(f"/api/auth/verify-email?token=bad-token-{index}")
            assert response.status_code == 400
        limited = client.get("/api/auth/verify-email?token=bad-token-final")
        assert limited.status_code == 429


def test_smtp_verification_delivery(monkeypatch):
    from app.services import email_service

    sent_messages = []

    class SMTPStub:
        def __init__(self, _host, _port, timeout):
            assert timeout == 10

        def starttls(self):
            pass

        def login(self, _user, _password):
            pass

        def send_message(self, message):
            sent_messages.append(message)

        def quit(self):
            pass

        def __enter__(self):
            return self

        def __exit__(self, _exc_type, _exc_value, _traceback):
            self.quit()

    monkeypatch.setattr(email_service.smtplib, "SMTP", SMTPStub)
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.example.test")
    monkeypatch.setattr(settings, "SMTP_USER", "smtp-user")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "smtp-password")

    delivery = email_service.send_verification_email(
        "recipient@example.com",
        "Recipient",
        "one-time-token",
    )
    assert delivery == {"delivered": True, "mode": "smtp"}
    assert len(sent_messages) == 1
    assert sent_messages[0]["To"] == "recipient@example.com"

    reset_delivery = email_service.send_password_reset_email(
        "recipient@example.com",
        "Recipient",
        "reset-token-value",
    )
    assert reset_delivery == {"delivered": True, "mode": "smtp"}
    assert len(sent_messages) == 2
    assert sent_messages[1]["To"] == "recipient@example.com"
    assert "reset-token-value" in sent_messages[1].as_string()


def test_missing_smtp_reports_configuration_and_keeps_account_unverified(monkeypatch):
    monkeypatch.setattr("app.api.auth.domain_can_receive_email", lambda _email: True)
    monkeypatch.setattr(
        "app.api.auth.send_verification_email",
        lambda *_args: {"delivered": False, "mode": "smtp_unconfigured"},
    )
    email = f"no_smtp_{uuid.uuid4().hex[:8]}@example.com"
    with TestClient(app) as client:
        response = client.post("/api/auth/register", json={
            "full_name": "No SMTP User",
            "email": email,
            "password": "SecurePassword123!",
            "role": "requester",
        })
    assert response.status_code == 503
    assert "smtp is not configured" in response.json()["detail"].lower()

    db = SessionLocal()
    user = db.query(User).filter(User.email == email).first()
    assert user is not None
    assert user.is_verified is False
    assert user.email_verification_status == "PENDING_VERIFICATION"
    db.close()
