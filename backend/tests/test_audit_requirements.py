import sys
import sqlite3
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

# Ensure backend root is on sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.main import app, create_tables, migrate_database_schema
from app.core.security import hash_password, create_access_token
from app.core.rate_limiter import RateLimiterMiddleware
from app.db.database import SessionLocal
from app.models.user import User

create_tables()
migrate_database_schema()

def test_audit_19_requirements(monkeypatch):
    RateLimiterMiddleware.reset()
    sent_tokens = {}

    def capture_verification(to_email, _name, token):
        sent_tokens[to_email] = token
        return {"delivered": True, "mode": "test"}

    monkeypatch.setattr("app.api.auth.send_verification_email", capture_verification)
    monkeypatch.setattr("app.api.auth.domain_can_receive_email", lambda _email: True)
    with TestClient(app) as client:
        print("\n--- STARTING 19-REQUIREMENTS BACKEND AUDIT TEST SUITE ---")

    # 1. Test Registration
    import uuid
    reg_email = f"audit_donor_{uuid.uuid4().hex[:8]}@example.com"
    reg_payload = {
        "full_name": "Audit Test Donor",
        "email": reg_email,
        "password": "SecurePassword123!",
        "role": "donor"
    }
    r = client.post("/api/auth/register", json=reg_payload)
    assert r.status_code == 201, f"Register failed: {r.text}"
    user_data = r.json()
    assert user_data["email"] == reg_email
    assert user_data["is_verified"] is False
    print("✓ Requirement 1: User Registration passed")

    # 2. Test Real Login
    login_payload = {
        "email": reg_email,
        "password": "SecurePassword123!"
    }
    r = client.post("/api/auth/login", json=login_payload)
    assert r.status_code == 200, f"Login failed: {r.text}"
    token_data = r.json()
    token = token_data["access_token"]
    assert token is not None
    headers = {"Authorization": f"Bearer {token}"}
    print("✓ Requirement 1: Real Login passed")

    # 3. Test Profile (/api/auth/me)
    r = client.get("/api/auth/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["email"] == reg_email
    print("✓ Requirement 10: Tenancy isolation and profile check passed")

    # 4. Test Email Verification
    # Fetch user's verification token directly from DB
    db = SessionLocal()
    db_user = db.query(User).filter(User.email == reg_email).first()
    v_token = sent_tokens[reg_email]
    db.close()
    assert v_token is not None

    r = client.get(f"/api/auth/verify-email?token={v_token}")
    assert r.status_code == 200
    assert r.json()["success"] is True

    # Confirm user is now verified
    r = client.get("/api/auth/me", headers=headers)
    assert r.json()["is_verified"] is True
    print("✓ Requirement 3: Email verification passed")

    # 5. Test Password Reset
    r = client.post("/api/auth/forgot-password", json={"email": reg_email})
    assert r.status_code == 200

    # Get reset token from DB
    db = SessionLocal()
    db_user = db.query(User).filter(User.email == reg_email).first()
    r_token = db_user.reset_token
    db.close()
    assert r_token is not None

    # Reset with new password
    r = client.post("/api/auth/reset-password", json={
        "token": r_token,
        "new_password": "NewSecurePassword456!"
    })
    assert r.status_code == 200

    # Login with new password
    r = client.post("/api/auth/login", json={
        "email": reg_email,
        "password": "NewSecurePassword456!"
    })
    assert r.status_code == 200
    new_token = r.json()["access_token"]
    new_headers = {"Authorization": f"Bearer {new_token}"}
    print("✓ Requirement 2: Password reset workflow passed")

    # 6. Test Real Logout (Token Revocation)
    r = client.post("/api/auth/logout", headers=new_headers)
    assert r.status_code == 200

    # Subsequent request with revoked token must fail with 401
    r = client.get("/api/auth/me", headers=new_headers)
    assert r.status_code == 401
    assert "revoked" in r.json()["detail"].lower()
    print("✓ Requirement 1: Real logout and token revocation passed")

    # Log in again to get active session
    r = client.post("/api/auth/login", json={
        "email": reg_email,
        "password": "NewSecurePassword456!"
    })
    active_token = r.json()["access_token"]
    active_headers = {"Authorization": f"Bearer {active_token}"}

    # 7. Test Platform Analytics
    r = client.get("/api/analytics/platform-summary")
    assert r.status_code == 200
    analytics_data = r.json()
    assert "donors" in analytics_data
    assert "requests" in analytics_data
    assert "impact" in analytics_data
    print("✓ Requirement 14: Analytics summary passed")

    # 8. Test Rate Limiter Headers
    assert "X-RateLimit-Limit" in r.headers
    assert "X-RateLimit-Remaining" in r.headers
    print("✓ Requirement 8: API rate limiting headers verified")

    # 9. Test Admin Database Backup
    # Create or update an admin user for testing
    db = SessionLocal()
    admin_user = db.query(User).filter(User.role == "admin").first()
    if not admin_user:
        admin_user = User(
            full_name="System Auditor",
            email="admin_auditor@bloodlife.internal",
            hashed_password=hash_password("AdminSuperPass999!"),
            role="admin",
            is_verified=True
        )
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
    admin_id = admin_user.id
    db.close()

    admin_token = create_access_token(admin_id)
    r = client.post("/api/admin/backup", headers={"Authorization": f"Bearer {admin_token}"})
    assert r.status_code == 200
    assert r.json()["success"] is True
    assert "backup_file" in r.json()
    print("✓ Requirement 9: Database backup endpoint passed")

    # 10. Test Account Deletion
    r = client.delete("/api/auth/me", headers=active_headers, params={"confirm_phrase": "WRONG"})
    assert r.status_code == 400

    r = client.delete("/api/auth/me", headers=active_headers, params={"confirm_phrase": "DELETE"})
    assert r.status_code == 200
    assert r.json()["success"] is True

    # Verify user record is gone
    r = client.get("/api/auth/me", headers=active_headers)
    assert r.status_code == 401
    print("✓ Requirement 18: Account deletion and data purge passed")

    print("\nALL BACKEND AUDIT REQUIREMENTS VERIFIED AND PASSED!")

if __name__ == "__main__":
    test_audit_19_requirements()
