import uuid
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import app, create_tables, migrate_database_schema
from app.core.security import hash_password
from app.core.rate_limiter import RateLimiterMiddleware
from app.db.database import SessionLocal
from app.models.user import User

create_tables()
migrate_database_schema()


def register_approved(client: TestClient, role: str, prefix: str):
    suffix = uuid.uuid4().hex[:8]
    email = f"{prefix.lower()}_{suffix}@example.com"
    password = "SecurePassword123!"
    response = client.post("/api/auth/register", json={
        "full_name": f"{prefix} {suffix}",
        "email": email,
        "password": password,
        "role": role,
        "terms_accepted": True,
    })
    assert response.status_code == 201

    db = SessionLocal()
    user = db.query(User).filter(User.email == email).first()
    user.account_approval_status = "APPROVED"
    user.is_active = True
    user.is_verified = True
    user.email_admin_approved = True
    user.email_verification_status = "EMAIL_VERIFIED_MANUALLY"
    user.review_status = "APPROVED"
    db.commit()
    db.close()

    login = client.post("/api/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    return login.json()["user"], {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_stage2_role_separation_and_request_validation():
    RateLimiterMiddleware.reset()
    with TestClient(app) as client:
        donor, donor_headers = register_approved(client, "donor", "StageTwoDonor")
        requester, requester_headers = register_approved(client, "requester", "StageTwoRequester")

        donor_profile = client.post("/api/donors/me", headers=donor_headers, json={
            "blood_group": "O+",
            "full_name": donor["full_name"],
            "phone": "+919876543210",
            "profile_photo_url": "https://example.test/photo.jpg",
            "address": "12 BloodLife Road",
            "city": "Bengaluru",
            "state": "Karnataka",
            "district": "Bengaluru Urban",
            "pin_code": "560038",
            "date_of_birth": "1995-05-10",
            "preferred_contact_method": "phone",
            "emergency_available": True,
            "discovery_consent": True,
        })
        assert donor_profile.status_code == 201
        assert donor_profile.json()["profile_completion_percentage"] > 0
        assert donor_profile.json()["availability_status"] == "AVAILABLE"

        requester_as_donor = client.post("/api/donors/me", headers=requester_headers, json={
            "blood_group": "A+", "city": "Bengaluru"
        })
        assert requester_as_donor.status_code == 403

        donor_as_requester = client.post("/api/requests", headers=donor_headers, json={
            "blood_group": "O+", "hospital_name": "Test Hospital", "city": "Bengaluru"
        })
        assert donor_as_requester.status_code == 403

        invalid_group = client.post("/api/requests", headers=requester_headers, json={
            "blood_group": "A++", "hospital_name": "Test Hospital", "city": "Bengaluru"
        })
        assert invalid_group.status_code == 422


def test_requester_cancellation_requires_reason_and_masks_until_acceptance():
    RateLimiterMiddleware.reset()
    with TestClient(app) as client:
        donor, donor_headers = register_approved(client, "donor", "PrivacyDonor")
        requester, requester_headers = register_approved(client, "requester", "PrivacyRequester")

        client.post("/api/donors/me", headers=donor_headers, json={
            "blood_group": "O+", "phone": "+919111111111", "city": "Bengaluru",
            "discovery_consent": True,
        })

        created = client.post("/api/requests", headers=requester_headers, json={
            "blood_group": "O+",
            "units_required": 2,
            "hospital_name": "Private Test Hospital",
            "patient_name": "Protected Patient",
            "contact_phone": "+919222222222",
            "city": "Bengaluru",
            "urgency": "critical",
            "notes": "Test context",
        })
        assert created.status_code == 201
        request_id = created.json()["id"]

        missing_reason = client.patch(
            f"/api/requests/{request_id}/status",
            headers=requester_headers,
            json={"status": "cancelled"},
        )
        assert missing_reason.status_code == 422

        cancel = client.patch(
            f"/api/requests/{request_id}/status",
            headers=requester_headers,
            json={"status": "cancelled", "cancellation_reason": "Blood is no longer required"},
        )
        assert cancel.status_code == 200
        assert cancel.json()["status"] == "cancelled"
        assert cancel.json()["cancellation_reason"] == "Blood is no longer required"

        requester_as_donor = client.get("/api/donors/me", headers=requester_headers)
        assert requester_as_donor.status_code == 403


def test_availability_state_blocks_acceptance():
    RateLimiterMiddleware.reset()
    with TestClient(app) as client:
        donor, donor_headers = register_approved(client, "donor", "UnavailableDonor")
        requester, requester_headers = register_approved(client, "requester", "UnavailableRequester")

        profile = client.post("/api/donors/me", headers=donor_headers, json={
            "blood_group": "O+", "phone": "+919333333333", "city": "Bengaluru",
            "discovery_consent": True,
        })
        assert profile.status_code == 201

        unavailable = client.patch("/api/donors/me/availability", headers=donor_headers, json={
            "is_available": False,
            "availability_status": "PERMANENTLY_UNAVAILABLE",
        })
        assert unavailable.status_code == 200
        assert unavailable.json()["is_available"] is False

        created = client.post("/api/requests", headers=requester_headers, json={
            "blood_group": "O+", "hospital_name": "Test Hospital", "city": "Bengaluru"
        })
        assert created.status_code == 201

        notifications = client.get("/api/notifications", headers=donor_headers).json()
        assert not any(n["request_id"] == created.json()["id"] for n in notifications)
