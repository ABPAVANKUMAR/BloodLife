import sys
import re
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.main import app, create_tables, migrate_database_schema
from app.core.security import hash_password
from app.db.database import SessionLocal
from app.models.user import User

create_tables()
migrate_database_schema()


def test_pending_registration_is_api_enforced():
    with TestClient(app) as client:
        suffix = uuid.uuid4().hex[:8]
        email = f"audit_pending_{suffix}@example.com"
        password = "SecurePassword123!"
        registered = client.post("/api/auth/register", json={
            "full_name": "Audit Pending User",
            "email": email,
            "password": password,
            "role": "requester",
            "terms_accepted": True,
        })
        assert registered.status_code == 201
        reference = registered.json()["registration_reference"]

        login = client.post("/api/auth/login", json={"email": email, "password": password})
        assert login.status_code == 403

        status_response = client.get(f"/api/auth/account-status/{reference}")
        assert status_response.status_code == 200
        assert status_response.json()["account_status"] == "PENDING"


def test_admin_approval_does_not_assert_email_ownership():
    with TestClient(app) as client:
        suffix = uuid.uuid4().hex[:8]
        admin_email = f"review_admin_{suffix}@example.com"
        account_email = f"review_user_{suffix}@example.com"
        db = SessionLocal()
        admin = User(
            full_name="Review Administrator",
            email=admin_email,
            hashed_password=hash_password("SecurePassword123!"),
            role="admin",
            is_active=True,
            is_verified=True,
            account_approval_status="APPROVED",
        )
        db.add(admin)
        db.commit()
        db.close()

        registration = client.post("/api/auth/register", json={
            "full_name": "Email Review User",
            "email": account_email,
            "password": "SecurePassword123!",
            "role": "requester",
            "terms_accepted": True,
        })
        assert registration.status_code == 201
        account_id = registration.json()["id"]

        login = client.post("/api/auth/login", json={
            "email": admin_email,
            "password": "SecurePassword123!",
        })
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        email_review = client.post(
            f"/api/admin/accounts/{account_id}/email-review",
            headers=headers,
            json={
                "action": "reviewed",
                "method": "manual review",
                "evidence_note": "Contact details reviewed; mailbox ownership not confirmed.",
            },
        )
        assert email_review.status_code == 200

        approval = client.post(
            f"/api/admin/accounts/{account_id}/review",
            headers=headers,
            json={"action": "approve", "reason": "Application reviewed."},
        )
        assert approval.status_code == 200
        assert approval.json()["is_verified"] is False


def test_pending_user_can_submit_requested_information_with_registration_reference():
    with TestClient(app) as client:
        suffix = uuid.uuid4().hex[:8]
        admin_email = f"info_admin_{suffix}@example.com"
        registration = client.post("/api/auth/register", json={
            "full_name": "Information Request User",
            "email": f"info_user_{suffix}@example.com",
            "password": "SecurePassword123!",
            "role": "requester",
            "terms_accepted": True,
        })
        assert registration.status_code == 201
        assert re.fullmatch(r"BL-[A-F0-9]{32}", registration.json()["registration_reference"])

        db = SessionLocal()
        admin = User(
            full_name="Information Review Administrator",
            email=admin_email,
            hashed_password=hash_password("SecurePassword123!"),
            role="admin",
            is_active=True,
            is_verified=True,
            account_approval_status="APPROVED",
        )
        db.add(admin)
        db.commit()
        db.close()

        login = client.post("/api/auth/login", json={
            "email": admin_email,
            "password": "SecurePassword123!",
        })
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        requested = client.post(
            f"/api/admin/accounts/{registration.json()['id']}/request-information",
            headers=headers,
            json={"message": "Please confirm your current phone number."},
        )
        assert requested.status_code == 200

        submitted = client.post("/api/auth/submit-information", json={
            "registration_reference": registration.json()["registration_reference"],
            "information": "My current phone number is on my application.",
        })
        assert submitted.status_code == 200

        status_response = client.get(
            f"/api/auth/account-status/{registration.json()['registration_reference']}"
        )
        assert status_response.json()["profile_completion_status"] == "SUBMITTED"

        repeated = client.post("/api/auth/submit-information", json={
            "registration_reference": registration.json()["registration_reference"],
            "information": "Trying to submit again.",
        })
        assert repeated.status_code == 409
