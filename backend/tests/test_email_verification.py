import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Ensure backend root is on sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

import pytest
from fastapi.testclient import TestClient

from app.main import app, create_tables, migrate_database_schema
from app.core.config import settings
from app.core.rate_limiter import RateLimiterMiddleware
from app.db.database import SessionLocal
from app.models.user import User

create_tables()
migrate_database_schema()

@pytest.fixture(autouse=True)
def reset_rate_limiter():
    RateLimiterMiddleware.reset()


def test_registration_does_not_expose_verification_token():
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
        assert db_user.verification_token_expires_at is not None

        # Expiry should be ~1 hour in the future (between 50 and 65 minutes from now)
        expires_at = db_user.verification_token_expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        time_diff = (expires_at - now).total_seconds()
        assert 3000 < time_diff < 3700, f"Expiry diff was {time_diff}s, expected ~3600s"
        db.close()


def test_email_verification_success_flow():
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
        token = db_user.verification_token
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
        assert db_user.verification_token is None
        assert db_user.verification_token_expires_at is None
        db.close()


def test_verify_email_already_verified():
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
        token = db_user.verification_token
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


def test_verify_email_expired_token():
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
        token = db_user.verification_token
        # Set expiry to 10 minutes ago
        db_user.verification_token_expires_at = datetime.now(timezone.utc) - timedelta(minutes=10)
        db.commit()
        db.close()

        res = client.get(f"/api/auth/verify-email?token={token}")
        assert res.status_code == 400
        detail = res.json()["detail"].lower()
        assert "expired" in detail
        assert "1 hour" in detail


def test_resend_verification_cooldown_and_rate_limit():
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


def test_dev_verify_mechanism():
    """Requirement 3: Secure dev-only mechanism works in dev, blocked with 403 in production."""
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

        # 1. In development, dev-verify succeeds
        assert settings.ENVIRONMENT.lower() == "development"
        res = client.post("/api/auth/dev-verify", headers=headers)
        assert res.status_code == 200
        assert res.json()["success"] is True

        # Check user is verified in DB
        db = SessionLocal()
        db_user = db.query(User).filter(User.email == reg_email).first()
        assert db_user.is_verified is True
        db.close()

        # 2. In production, dev-verify is strictly blocked (HTTP 403)
        old_env = settings.ENVIRONMENT
        try:
            settings.ENVIRONMENT = "production"
            res = client.post("/api/auth/dev-verify", headers=headers)
            assert res.status_code == 403
            assert "disabled in production" in res.json()["detail"].lower()
        finally:
            settings.ENVIRONMENT = old_env


def test_forgot_password_no_token_leak():
    """Requirement 1 & 10: Forgot password response does not leak reset token or testing strings."""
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
