import uuid
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import app, create_tables, migrate_database_schema
from app.core.rate_limiter import RateLimiterMiddleware
from app.core.security import hash_password
from app.db.database import SessionLocal
from app.models.user import User
from app.models.blood_request import BloodRequest

create_tables()
migrate_database_schema()


def create_approved_user(client: TestClient, role: str, prefix: str):
    suffix = uuid.uuid4().hex[:8]
    email = f"{prefix.lower()}_{suffix}@example.com"
    password = "SecurePassword123!"
    registration = client.post("/api/auth/register", json={
        "full_name": f"{prefix} {suffix}",
        "email": email,
        "password": password,
        "role": role,
        "terms_accepted": True,
    })
    assert registration.status_code == 201

    db = SessionLocal()
    user = db.query(User).filter(User.email == email).first()
    user.account_approval_status = "APPROVED"
    user.is_active = True
    user.is_verified = True
    user.email_admin_approved = True
    user.email_verification_status = "EMAIL_VERIFIED_MANUALLY"
    db.commit()
    db.close()

    login = client.post("/api/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    return login.json()["user"], {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_scheduled_request_validation_and_duplicate_prevention():
    RateLimiterMiddleware.reset()
    with TestClient(app) as client:
        requester, headers = create_approved_user(client, "requester", "ScheduledRequester")

        missing_date = client.post("/api/requests", headers=headers, json={
            "blood_group": "O+",
            "component_type": "RED_BLOOD_CELLS",
            "request_classification": "SCHEDULED",
            "hospital_name": "Scheduled Hospital",
            "city": "Bengaluru",
        })
        assert missing_date.status_code == 422

        payload = {
            "blood_group": "O+",
            "component_type": "RED_BLOOD_CELLS",
            "request_classification": "SCHEDULED",
            "hospital_name": "Scheduled Hospital",
            "required_date": "2099-12-31",
            "city": "Bengaluru",
            "urgency": "normal",
        }
        created = client.post("/api/requests", headers=headers, json=payload)
        assert created.status_code == 201
        assert created.json()["request_classification"] == "SCHEDULED"
        assert created.json()["component_type"] == "RED_BLOOD_CELLS"

        duplicate = client.post("/api/requests", headers=headers, json=payload)
        assert duplicate.status_code == 409


def test_expired_request_is_closed_and_cannot_be_accepted():
    RateLimiterMiddleware.reset()
    with TestClient(app) as client:
        _, donor_headers = create_approved_user(client, "donor", "ExpiredDonor")
        _, requester_headers = create_approved_user(client, "requester", "ExpiredRequester")

        client.post("/api/donors/me", headers=donor_headers, json={
            "blood_group": "O+",
            "phone": "+919444444444",
            "city": "Bengaluru",
            "discovery_consent": True,
        })
        created = client.post("/api/requests", headers=requester_headers, json={
            "blood_group": "O+",
            "hospital_name": "Expiry Hospital",
            "city": "Bengaluru",
            "urgency": "normal",
        })
        assert created.status_code == 201
        request_id = created.json()["id"]

        db = SessionLocal()
        blood_request = db.query(BloodRequest).filter_by(id=request_id).first()
        blood_request.expires_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
        db.close()

        open_requests = client.get("/api/requests", headers=donor_headers)
        assert open_requests.status_code == 200
        assert all(item["id"] != request_id for item in open_requests.json())

        notifications = client.get("/api/notifications", headers=donor_headers).json()
        participation_id = next((item["participation_id"] for item in notifications if item["request_id"] == request_id), None)
        if participation_id:
            accepted = client.post(f"/api/lifecycle/participations/{participation_id}/accept", headers=donor_headers)
            assert accepted.status_code == 409


def test_notification_preferences_are_database_backed():
    RateLimiterMiddleware.reset()
    with TestClient(app) as client:
        _, headers = create_approved_user(client, "requester", "PreferenceUser")

        preferences = client.get("/api/notifications/preferences", headers=headers)
        assert preferences.status_code == 200
        assert preferences.json()["notification_match_updates"] is True

        updated = client.patch("/api/notifications/preferences", headers=headers, json={
            "notification_match_updates": False,
            "notification_request_updates": False,
        })
        assert updated.status_code == 200
        assert updated.json()["notification_match_updates"] is False


def test_abuse_report_creation_and_admin_resolution_isolated():
    RateLimiterMiddleware.reset()
    with TestClient(app) as client:
        requester, requester_headers = create_approved_user(client, "requester", "ReportRequester")
        _other, _other_headers = create_approved_user(client, "donor", "ReportedDonor")

        db = SessionLocal()
        admin_email = f"stage4_admin_{uuid.uuid4().hex[:8]}@example.com"
        admin = User(
            full_name="Stage4 Admin",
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
        assert login.status_code == 200
        admin_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        report = client.post("/api/reports", headers=requester_headers, json={
            "category": "fraud",
            "description": "The account repeatedly requested blood after the patient need ended.",
        })
        assert report.status_code == 201

        mine = client.get("/api/reports/mine", headers=requester_headers)
        assert mine.status_code == 200
        assert mine.json()[0]["status"] == "OPEN"

        queue = client.get("/api/reports", headers=admin_headers)
        assert queue.status_code == 200

        resolved = client.patch(
            f"/api/reports/{report.json()['id']}/resolve",
            headers=admin_headers,
            json={"action": "resolve", "resolution": "Reviewed and the confirmed duplicate request was removed."},
        )
        assert resolved.status_code == 200
        assert resolved.json()["status"] == "RESOLVED"

        unauthorized = client.get("/api/reports", headers=requester_headers)
        assert unauthorized.status_code == 403
