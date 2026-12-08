import sys
import os
from datetime import date, timedelta

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app, startup_event
from app.core.rate_limiter import RateLimiterMiddleware
from app.db.database import SessionLocal
from app.models.user import User as UserModel
from app.models.certificate import Certificate
from app.core.security import hash_password
from fastapi.testclient import TestClient

def run_tests():
    print("=== Starting BloodLife Complete Lifecycle Tests ===")
    RateLimiterMiddleware.reset()
    startup_event()
    print("1. Database tables initialized & migrations applied.")

    client = TestClient(app)

    # 1. Health Check
    res = client.get("/api/health")
    assert res.status_code == 200, f"Health check failed: {res.text}"
    print("2. Health check OK.")

    # 2. Setup Requester & Donor Accounts
    # Register/Login Requester
    req_email = "lifecycle.requester@example.com"
    req_password = "Password123!"
    req_reg = client.post("/api/auth/register", json={
        "full_name": "Dr. Sunita Requester",
        "email": req_email,
        "password": req_password,
        "role": "requester"
    })
    req_login = client.post("/api/auth/login", json={"email": req_email, "password": req_password})
    assert req_login.status_code == 200
    req_token = req_login.json()["access_token"]
    req_headers = {"Authorization": f"Bearer {req_token}"}
    req_user_id = req_login.json()["user"]["id"]
    print(f"3. Requester authenticated (User ID #{req_user_id}).")

    # Register/Login Donor
    donor_email = "lifecycle.donor@example.com"
    donor_password = "Password123!"
    donor_reg = client.post("/api/auth/register", json={
        "full_name": "Rohan Sharma Donor",
        "email": donor_email,
        "password": donor_password,
        "role": "donor"
    })
    donor_login = client.post("/api/auth/login", json={"email": donor_email, "password": donor_password})
    assert donor_login.status_code == 200
    donor_token = donor_login.json()["access_token"]
    donor_headers = {"Authorization": f"Bearer {donor_token}"}
    donor_user_id = donor_login.json()["user"]["id"]
    print(f"4. Donor authenticated (User ID #{donor_user_id}).")

    # Setup Donor Profile (O+, Bengaluru, consenting, available)
    prof_res = client.get("/api/donors/me", headers=donor_headers)
    if prof_res.status_code == 404:
        prof_res = client.post("/api/donors/me", headers=donor_headers, json={
            "blood_group": "O+",
            "full_name": "Rohan Sharma Donor",
            "phone": "+919888877777",
            "city": "Bengaluru",
            "locality": "Whitefield",
            "latitude": 12.9698,
            "longitude": 77.7499,
            "discovery_consent": True,
            "last_donation_date": None
        })
    else:
        prof_res = client.patch("/api/donors/me", headers=donor_headers, json={
            "is_available": True,
            "discovery_consent": True,
            "city": "Bengaluru",
            "locality": "Whitefield",
            "latitude": 12.9698,
            "longitude": 77.7499,
            "last_donation_date": None
        })
    assert prof_res.status_code in (200, 201), f"Profile setup failed: {prof_res.text}"
    donor_profile_id = prof_res.json()["id"]
    print(f"5. Donor Profile ready (Profile ID #{donor_profile_id}, Group: O+).")

    # 3. Requester Creates Emergency Blood Request
    req_create = client.post("/api/requests", headers=req_headers, json={
        "blood_group": "O+",
        "units_required": 2,
        "hospital_name": "Victoria Hospital Trauma Center",
        "city": "Bengaluru",
        "locality": "Chamrajpet",
        "latitude": 12.9625,
        "longitude": 77.5752,
        "urgency": "critical",
        "notes": "Emergency ICU requirement for surgery"
    })
    assert req_create.status_code == 201, f"Blood request failed: {req_create.text}"
    request_data = req_create.json()
    request_id = request_data["id"]
    print(f"6. Emergency Request #{request_id} created for {request_data['units_required']} units.")

    # 4. Donor Notifications & Participations
    donor_notifs = client.get("/api/notifications", headers=donor_headers)
    assert donor_notifs.status_code == 200
    notif_list = donor_notifs.json()
    assert len(notif_list) > 0, "Donor should have received a notification!"
    matching_notif = next((n for n in notif_list if n["request_id"] == request_id), None)
    assert matching_notif is not None, f"Matching notification for request #{request_id} not found"
    assert matching_notif["request"] is not None
    assert matching_notif["request"]["blood_group"] == "O+"
    assert matching_notif["request"]["hospital_name"] == "Victoria Hospital Trauma Center"
    assert matching_notif["participation_id"] is not None
    part_id = matching_notif["participation_id"]
    print(f"7. Donor received notification #{matching_notif['id']} with Request details & Participation #{part_id}.")

    # Unread count check
    unread_res = client.get("/api/notifications/unread-count", headers=donor_headers)
    assert unread_res.status_code == 200
    assert unread_res.json()["unread_count"] > 0
    print("   Unread notification count verified.")

    # Mark notification as read
    read_res = client.patch(f"/api/notifications/{matching_notif['id']}/read", headers=donor_headers)
    assert read_res.status_code == 200
    print("   Notification read/unread transition verified.")

    # 5. Donor Accepts Request
    accept_res = client.post(f"/api/lifecycle/participations/{part_id}/accept", headers=donor_headers)
    assert accept_res.status_code == 200, f"Accept failed: {accept_res.text}"
    accept_data = accept_res.json()
    assert accept_data["status"] == "ACCEPTED"
    assert accept_data["accepted_at"] is not None
    print(f"8. Donor accepted participation #{part_id}. Status: ACCEPTED.")

    # Duplicate Acceptance prevention check
    dup_accept = client.post(f"/api/lifecycle/participations/{part_id}/accept", headers=donor_headers)
    assert dup_accept.status_code == 409, "Duplicate acceptance must be rejected with 409"
    print("   Duplicate acceptance prevention verified (409 Conflict).")

    # Requester receives acceptance notification
    req_notifs = client.get("/api/notifications", headers=req_headers)
    req_notif_list = req_notifs.json()
    accepted_notif = next((n for n in req_notif_list if n["notification_type"] == "donor_accepted"), None)
    assert accepted_notif is not None, "Requester must receive donor_accepted notification"
    print("   Requester notified of donor acceptance.")

    # 6. Donor Reports Donation Occurred
    today_str = date.today().strftime("%Y-%m-%d")
    report_res = client.post(f"/api/lifecycle/participations/{part_id}/report-donation", headers=donor_headers, json={
        "donation_date": today_str,
        "hospital_name": "Victoria Hospital Blood Center",
        "hospital_location": "Chamrajpet, Bengaluru",
        "units_donated": 1,
        "proof_reference": "DON-VIC-98214",
        "donor_notes": "Completed donation in afternoon session."
    })
    assert report_res.status_code == 200, f"Report donation failed: {report_res.text}"
    reported_data = report_res.json()
    assert reported_data["status"] == "DONATION_REPORTED"
    assert reported_data["proof_reference"] == "DON-VIC-98214"
    print("9. Donor reported donation details. Status: DONATION_REPORTED.")

    # 7. Verification Workflow & Self-Verification Prevention
    # Donor tries to verify their own donation -> MUST BE FORBIDDEN
    self_verify = client.post(f"/api/lifecycle/participations/{part_id}/verify", headers=donor_headers, json={
        "outcome": "VERIFIED",
        "units_verified": 1,
        "verification_notes": "Attempting self verification"
    })
    assert self_verify.status_code == 403, "Donors MUST NOT be permitted to verify their own donations!"
    print("10. Security: Self-verification strictly forbidden (403 Forbidden).")

    # Requester views participations for their request
    parts_res = client.get(f"/api/lifecycle/requests/{request_id}/participations", headers=req_headers)
    assert parts_res.status_code == 200
    req_parts = parts_res.json()
    assert len(req_parts) > 0
    assert req_parts[0]["status"] == "DONATION_REPORTED"
    print("11. Requester retrieved pending donation review.")

    # Requester Confirms Donation (Stage 1)
    confirm_res = client.post(f"/api/lifecycle/participations/{part_id}/requester-confirm", headers=req_headers, json={
        "confirmation": "CONFIRM",
        "confirmed_units": 1,
        "notes": "Verified with hospital blood bank slip DON-VIC-98214"
    })
    assert confirm_res.status_code == 200, f"Requester confirmation failed: {confirm_res.text}"
    c_data = confirm_res.json()
    assert c_data["status"] == "REQUESTER_CONFIRMED"
    print("12. Requester confirmed donation. Status: REQUESTER_CONFIRMED (Stage 1 OK).")

    # Ensure Admin account is ready
    db_admin = SessionLocal()
    admin_user = db_admin.query(UserModel).filter(UserModel.email == "admin.lifecycle@example.com").first()
    if not admin_user:
        admin_user = UserModel(
            full_name="System Administrator",
            email="admin.lifecycle@example.com",
            hashed_password=hash_password("Password123!"),
            role="admin",
            is_active=True
        )
        db_admin.add(admin_user)
        db_admin.commit()
    db_admin.close()

    admin_login_res = client.post("/api/auth/login", json={"email": "admin.lifecycle@example.com", "password": "Password123!"})
    assert admin_login_res.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login_res.json()['access_token']}"}

    # Admin Approves Donation (Stage 2)
    admin_res = client.post(f"/api/lifecycle/participations/{part_id}/admin-decision", headers=admin_headers, json={
        "decision": "APPROVE",
        "admin_notes": "Verified hospital records and confirmed requester submission."
    })
    assert admin_res.status_code == 200, f"Admin approval failed: {admin_res.text}"
    assert admin_res.json()["participation"]["status"] == "COMPLETED"
    print("12b. Admin approved donation. Status: COMPLETED, Certificate Issued (Stage 2 OK).")

    # Check partial fulfillment
    req_check = client.get(f"/api/requests/{request_id}", headers=req_headers)
    assert req_check.status_code == 200
    req_status_data = req_check.json()
    assert req_status_data["units_fulfilled"] == 1
    assert req_status_data["units_required"] == 2
    assert req_status_data["status"] == "matched", "Partially fulfilled request should remain matched, not fulfilled"
    print("13. Partial fulfillment verified (1 of 2 units fulfilled, request remains active).")

    # 8. Donor History & Certificate
    history_res = client.get("/api/lifecycle/history", headers=donor_headers)
    assert history_res.status_code == 200
    history = history_res.json()
    assert len(history) > 0
    rec = history[0]
    assert rec["donor_name"] == "Rohan Sharma Donor"
    assert rec["units_donated"] == 1
    assert rec["certificate_id"] is not None
    cert_id = rec["certificate_id"]
    cert_num = rec["certificate_number"]
    print(f"14. Donor History updated with verified record #{rec['id']} and Certificate #{cert_num}.")

    # Download PDF certificate
    dl_res = client.get(f"/api/lifecycle/certificates/{cert_id}/download", headers=donor_headers)
    assert dl_res.status_code == 200
    assert dl_res.headers["content-type"] == "application/pdf"
    assert len(dl_res.content) > 1000, "PDF content should be valid generated binary"
    print(f"15. E-Certificate PDF generated and downloaded ({len(dl_res.content)} bytes).")

    # Unauthorized user cannot download certificate
    unauth_dl = client.get(f"/api/lifecycle/certificates/{cert_id}/download", headers=req_headers)
    assert unauth_dl.status_code == 403, "Other users must be forbidden from downloading private certificates"
    print("16. Authorization verified: Other users cannot download private certificate (403 Forbidden).")

    # Public Verification Page Endpoint
    # Retrieve certificate verification code from database
    db = SessionLocal()
    cert_model = db.query(Certificate).filter(Certificate.id == cert_id).first()
    v_code = cert_model.verification_code
    db.close()

    pub_verify = client.get(f"/api/lifecycle/certificates/public-verify/{v_code}")
    assert pub_verify.status_code == 200, f"Public verification failed: {pub_verify.text}"
    pub_data = pub_verify.json()
    assert pub_data["is_valid"] is True
    assert pub_data["certificate_number"] == cert_num
    assert pub_data["donor_name"] == "Rohan Sharma Donor"
    assert "phone" not in pub_data, "Public verification must NEVER expose donor phone numbers"
    assert "coordinates" not in pub_data, "Public verification must NEVER expose exact coordinates"
    print(f"17. Public Certificate Verification OK for code: {v_code[:8]}... (Privacy preserved).")

    # 9. Deferral Policy & Donor Eligibility
    def_res = client.get("/api/lifecycle/deferral-status", headers=donor_headers)
    assert def_res.status_code == 200
    def_data = def_res.json()
    assert def_data["deferral_days"] == 90
    assert def_data["is_currently_eligible"] is False, "Donor just donated and must be in deferral window"
    assert def_data["days_remaining"] > 0
    assert def_data["next_eligible_date"] is not None
    print(f"18. Clinical Deferral verified: {def_data['days_remaining']} days remaining until {def_data['next_eligible_date']}.")

    # Admin policy update: Set user role to 'admin' in database
    db_admin = SessionLocal()
    admin_user = db_admin.query(UserModel).filter(UserModel.email == "admin.lifecycle@example.com").first()
    if not admin_user:
        admin_user = UserModel(
            full_name="System Administrator",
            email="admin.lifecycle@example.com",
            hashed_password=hash_password("Password123!"),
            role="admin",
            is_active=True
        )
        db_admin.add(admin_user)
        db_admin.commit()
    db_admin.close()

    admin_token_res = client.post("/api/auth/login", json={"email": "admin.lifecycle@example.com", "password": "Password123!"})
    assert admin_token_res.status_code == 200, f"Admin login failed: {admin_token_res.text}"
    admin_token = admin_token_res.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    update_policy = client.patch("/api/lifecycle/deferral-policy", headers=admin_headers, json={"deferral_days": 90, "description": "National whole blood recovery policy"})
    assert update_policy.status_code == 200
    assert update_policy.json()["deferral_days"] == 90
    print("19. Admin Deferral Policy Configuration OK.")

    # Mark all notifications read
    read_all = client.patch("/api/notifications/read-all", headers=donor_headers)
    assert read_all.status_code == 200
    print("20. Mark all notifications as read OK.")

    print("\n=== ALL 20 LIFECYCLE TESTS PASSED PERFECTLY! ===")

if __name__ == "__main__":
    run_tests()
