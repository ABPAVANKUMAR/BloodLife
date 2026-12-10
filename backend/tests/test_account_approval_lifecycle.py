import sys
import uuid
from pathlib import Path
from datetime import datetime, timezone

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from fastapi.testclient import TestClient

from app.main import app, create_tables, migrate_database_schema
from app.core.security import hash_password
from app.db.database import SessionLocal
from app.models.user import User


create_tables()
migrate_database_schema()


def test_terms_pending_approval_and_donor_profile():
    with TestClient(app) as client:
        suffix = uuid.uuid4().hex[:8]
        email = f"approval_{suffix}@example.com"
        password = "SecurePassword123!"

        missing_terms = client.post("/api/auth/register", json={
            "full_name": "Pending Donor",
            "email": email,
            "password": password,
            "role": "donor",
        })
        assert missing_terms.status_code == 422

        registered = client.post("/api/auth/register", json={
            "full_name": "Pending Donor",
            "email": email,
            "password": password,
            "role": "donor",
            "phone": "+919876543210",
            "terms_accepted": True,
            "terms_version": "1.0",
        })
        assert registered.status_code == 201
        assert registered.json()["account_approval_status"] == "PENDING"

        blocked = client.post("/api/auth/login", json={"email": email, "password": password})
        assert blocked.status_code == 403
        assert "awaiting administrator approval" in blocked.json()["detail"].lower()

        db = SessionLocal()
        user = db.query(User).filter(User.email == email).first()
        user_id = user.id
        admin = User(
            full_name="Test Admin",
            email=f"admin_{suffix}@example.com",
            hashed_password=hash_password(password),
            role="admin",
            account_approval_status="APPROVED",
            email_admin_approved=True,
            is_active=True,
            is_verified=False,
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        admin_email = admin.email
        db.close()

        login_admin = client.post("/api/auth/login", json={
            "email": admin_email,
            "password": password,
        })
        assert login_admin.status_code == 200
        admin_headers = {"Authorization": f"Bearer {login_admin.json()['access_token']}"}

        approved = client.post(
            f"/api/admin/accounts/{user_id}/review",
            headers=admin_headers,
            json={"action": "approve", "reason": "Registration details reviewed."},
        )
        assert approved.status_code == 200

        login = client.post("/api/auth/login", json={"email": email, "password": password})
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        created = client.post("/api/donors/me", headers=headers, json={
            "blood_group": "O+",
            "full_name": "Pending Donor",
            "phone": "+919876543210",
            "city": "Bengaluru",
            "locality": "Indiranagar",
            "state": "Karnataka",
            "district": "Bengaluru Urban",
            "pin_code": "560038",
            "date_of_birth": "1995-05-10",
            "gender": "Female",
            "discovery_consent": True,
        })
        assert created.status_code == 201, created.text

        updated = client.patch("/api/donors/me", headers=headers, json={
            "city": "Mysuru",
            "district": "Mysuru",
            "pin_code": "570001",
        })
        assert updated.status_code == 200
        assert updated.json()["city"] == "Mysuru"
