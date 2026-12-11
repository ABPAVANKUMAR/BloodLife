import sys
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


def test_registration_uses_manual_email_review_status():
    with TestClient(app) as client:
        email = f"manual_review_{uuid.uuid4().hex[:8]}@example.com"
        response = client.post("/api/auth/register", json={
            "full_name": "Manual Review User",
            "email": email,
            "password": "SecurePassword123!",
            "role": "requester",
            "terms_accepted": True,
        })
        assert response.status_code == 201
        data = response.json()
        assert data["email_verification_status"] == "NOT_REVIEWED"
        assert data["registration_reference"].startswith("BL-")


def test_forgot_password_records_request_without_token_leak():
    with TestClient(app) as client:
        email = f"recovery_{uuid.uuid4().hex[:8]}@example.com"
        client.post("/api/auth/register", json={
            "full_name": "Recovery User",
            "email": email,
            "password": "SecurePassword123!",
            "role": "donor",
            "terms_accepted": True,
        })
        response = client.post("/api/auth/forgot-password", json={"email": email})
        assert response.status_code == 200
        assert "administrator" in response.json()["message"].lower()
        assert "token" not in response.json()["message"].lower()
