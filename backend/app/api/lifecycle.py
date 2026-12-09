import os
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Response
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.models.blood_request import BloodRequest
from app.models.donor_profile import DonorProfile
from app.models.donation_participation import DonationParticipation
from app.models.donation_record import DonationRecord
from app.models.certificate import Certificate
from app.models.deferral_policy import DeferralPolicy
from app.core.dependencies import get_verified_user
from app.schemas.donation_lifecycle import (
    DonationParticipationResponse,
    DonationReportInput,
    DonationVerificationInput,
    RequesterConfirmationInput,
    AdminDecisionInput,
    CertificateRevokeInput,
    AdminDonationQueueItem,
    AuditLogResponse,
    DonationRecordResponse,
    CertificateResponse,
    PublicCertificateVerifyResponse,
    DeferralPolicyResponse,
    DeferralPolicyUpdate,
    RequestSummary,
    ContactExchangeResponse
)
from app.core.config import settings
from app.services.certificate_service import generate_certificate_pdf
from app.services.lifecycle_service import (
    ACTIVE_CONTACT_EXCHANGE_STATUSES,
    donor_accept_request,
    donor_decline_request,
    donor_report_donation,
    requester_confirm_or_reject_donation,
    admin_process_donation_decision,
    admin_revoke_certificate,
    get_admin_verification_queue_items,
    get_participation_audit_trail,
    get_authorized_contact_exchange,
    verify_donation,
    calculate_donor_eligibility,
    get_or_create_deferral_policy
)

router = APIRouter(
    prefix="/api/lifecycle",
    tags=["Donation Lifecycle"]
)


def enrich_participation(
    db: Session,
    part: DonationParticipation,
    viewer_user: Optional[User] = None
) -> DonationParticipationResponse:
    """
    Helper to attach request summary, donor details, and conditionally unlocked
    contact details ONLY when the participation is ACCEPTED (or beyond) AND
    the viewer is an authorized participant (request owner, accepting donor, or admin).
    """
    res = DonationParticipationResponse.model_validate(part)

    req = db.query(BloodRequest).filter(BloodRequest.id == part.request_id).first()
    requester = db.query(User).filter(User.id == req.requester_id).first() if req else None
    donor_user = db.query(User).filter(User.id == part.donor_user_id).first()
    donor_prof = db.query(DonorProfile).filter(DonorProfile.id == part.donor_id).first()

    is_accepted_state = part.status in ACTIVE_CONTACT_EXCHANGE_STATUSES
    is_authorized_viewer = (
        viewer_user is None
        or viewer_user.role == "admin"
        or viewer_user.id == part.donor_user_id
        or (req is not None and viewer_user.id == req.requester_id)
    )
    can_exchange_contacts = is_accepted_state and is_authorized_viewer
    res.contact_exchange_unlocked = can_exchange_contacts

    if req:
        req_name = requester.full_name if requester else f"Requester #{req.requester_id}"
        res.request = RequestSummary(
            id=req.id,
            requester_name=req_name,
            patient_name=getattr(req, "patient_name", None),
            blood_group=req.blood_group,
            units_required=req.units_required,
            units_fulfilled=getattr(req, "units_fulfilled", 0) or 0,
            hospital_name=req.hospital_name,
            city=req.city,
            locality=req.locality,
            urgency=req.urgency,
            status=req.status,
            required_date=getattr(req, "required_date", None),
            requester_phone=req.contact_phone if can_exchange_contacts else None,
            requester_email=(requester.email if (requester and can_exchange_contacts) else None),
            notes=req.notes,
            created_at=req.created_at
        )

    # Privacy protection: only reveal donor identity & contacts to requester after acceptance
    if can_exchange_contacts:
        if donor_user:
            res.donor_name = donor_user.full_name
            res.donor_email = donor_user.email
        if donor_prof:
            res.donor_blood_group = donor_prof.blood_group
            res.donor_phone = donor_prof.phone
            res.donor_city = donor_prof.city
            res.donor_locality = donor_prof.locality
            res.donor_is_available = donor_prof.is_available
        if req:
            res.requester_phone = req.contact_phone
        if requester:
            res.requester_email = requester.email
    else:
        # Before acceptance or if declined/cancelled: mask private contact details
        if viewer_user and viewer_user.id == part.donor_user_id and donor_user:
            res.donor_name = donor_user.full_name
        else:
            res.donor_name = f"Matched Donor #{part.donor_id}"
        if donor_prof:
            res.donor_blood_group = donor_prof.blood_group
        res.donor_phone = None
        res.donor_email = None
        res.donor_city = None
        res.donor_locality = None
        res.donor_is_available = None
        res.requester_phone = None
        res.requester_email = None

    # Discrepancy detection between donor-reported and requester-confirmed
    has_disc = False
    disc_details = []
    if part.requester_confirmed_date and part.donation_date and part.requester_confirmed_date != part.donation_date:
        has_disc = True
        disc_details.append(f"Date conflict: Donor ({part.donation_date}) vs Requester ({part.requester_confirmed_date})")
    if part.requester_confirmed_units and part.units_donated and part.requester_confirmed_units != part.units_donated:
        has_disc = True
        disc_details.append(f"Units conflict: Donor ({part.units_donated}) vs Requester ({part.requester_confirmed_units})")

    res.has_discrepancy = has_disc
    res.discrepancy_details = "; ".join(disc_details) if disc_details else None

    return res


# --------------------------------------------------
# DONOR: GET MY PARTICIPATIONS & ACCEPTED REQUESTS
# --------------------------------------------------

@router.get(
    "/participations/my",
    response_model=List[DonationParticipationResponse]
)
def get_my_participations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Retrieve all blood request participations for the authenticated donor.
    """
    participations = (
        db.query(DonationParticipation)
        .filter(DonationParticipation.donor_user_id == current_user.id)
        .order_by(DonationParticipation.created_at.desc())
        .all()
    )
    return [enrich_participation(db, p, current_user) for p in participations]


@router.get(
    "/participations/accepted",
    response_model=List[DonationParticipationResponse]
)
def get_my_accepted_participations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Retrieve accepted and ongoing blood request participations for the authenticated donor
    with unlocked requester contact details.
    """
    participations = (
        db.query(DonationParticipation)
        .filter(
            DonationParticipation.donor_user_id == current_user.id,
            DonationParticipation.status.in_(list(ACTIVE_CONTACT_EXCHANGE_STATUSES))
        )
        .order_by(DonationParticipation.accepted_at.desc(), DonationParticipation.updated_at.desc())
        .all()
    )
    return [enrich_participation(db, p, current_user) for p in participations]


# --------------------------------------------------
# DONOR: ACCEPT REQUEST
# --------------------------------------------------

@router.post(
    "/participations/{participation_id}/accept",
    response_model=DonationParticipationResponse
)
def accept_request_participation(
    participation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Donor accepts an emergency blood request and unlocks authorized contact exchange.
    """
    part = donor_accept_request(db, participation_id, current_user)
    return enrich_participation(db, part, current_user)


# --------------------------------------------------
# DONOR: DECLINE / REJECT REQUEST
# --------------------------------------------------

@router.post(
    "/participations/{participation_id}/decline",
    response_model=DonationParticipationResponse
)
def decline_request_participation(
    participation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Donor declines/rejects an emergency blood request.
    """
    part = donor_decline_request(db, participation_id, current_user)
    return enrich_participation(db, part, current_user)


@router.post(
    "/participations/{participation_id}/reject",
    response_model=DonationParticipationResponse
)
def reject_request_participation(
    participation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Alias for declining/rejecting an emergency blood request.
    """
    part = donor_decline_request(db, participation_id, current_user)
    return enrich_participation(db, part, current_user)


# --------------------------------------------------
# SECURE CONTACT EXCHANGE ENDPOINT
# --------------------------------------------------

@router.get(
    "/participations/{participation_id}/contact-exchange",
    response_model=ContactExchangeResponse
)
def get_participation_contact_exchange(
    participation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Retrieve exchanged contact details between the original requester and accepting donor.
    Strictly protected: returns 403 Forbidden for unauthorized users or unaccepted requests.
    """
    return get_authorized_contact_exchange(db, participation_id, current_user)


# --------------------------------------------------
# DONOR: REPORT DONATION DETAILS
# --------------------------------------------------

@router.post(
    "/participations/{participation_id}/report-donation",
    response_model=DonationParticipationResponse
)
def report_donation_details(
    participation_id: int,
    data: DonationReportInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Donor submits verified donation event details (date, hospital, proof reference, units).
    Transitions participation to VERIFICATION_PENDING.
    """
    part = donor_report_donation(
        db=db,
        participation_id=participation_id,
        donor_user=current_user,
        donation_date_val=data.donation_date,
        hospital_name_val=data.hospital_name,
        hospital_location_val=data.hospital_location,
        units_donated_val=data.units_donated,
        proof_reference_val=data.proof_reference,
        donor_notes_val=data.donor_notes
    )
    return enrich_participation(db, part, current_user)


# --------------------------------------------------
# REQUESTER: GET PARTICIPATIONS FOR A REQUEST
# --------------------------------------------------

@router.get(
    "/requests/{request_id}/participations",
    response_model=List[DonationParticipationResponse]
)
def get_request_participations(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Requester views all donor participations and progress for their blood request.
    """
    blood_req = db.query(BloodRequest).filter(BloodRequest.id == request_id).first()
    if not blood_req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Blood request not found"
        )

    if blood_req.requester_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view participations for this request"
        )

    parts = (
        db.query(DonationParticipation)
        .filter(DonationParticipation.request_id == request_id)
        .order_by(DonationParticipation.created_at.desc())
        .all()
    )
    return [enrich_participation(db, p, current_user) for p in parts]


# --------------------------------------------------
# REQUESTER: CONFIRM OR REJECT DONATION (STAGE 1)
# --------------------------------------------------

@router.post(
    "/participations/{participation_id}/requester-confirm",
    response_model=DonationParticipationResponse
)
def confirm_donation_requester(
    participation_id: int,
    data: RequesterConfirmationInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Original blood requester confirms or rejects the donor's self-reported donation.
    Mandatory Stage 1:
      - Only the original requester can confirm.
      - Donors cannot confirm their own donation.
      - Unrelated users cannot confirm another request's donation.
      - No certificate is generated at this stage.
    """
    part = requester_confirm_or_reject_donation(
        db=db,
        participation_id=participation_id,
        requester_user=current_user,
        confirmation=data.confirmation,
        confirmed_date=data.confirmed_date,
        confirmed_units=data.confirmed_units,
        rejection_reason=data.rejection_reason,
        notes=data.notes
    )
    return enrich_participation(db, part, current_user)


# --------------------------------------------------
# ADMIN: VERIFICATION QUEUE & DECISION (STAGE 2)
# --------------------------------------------------

@router.get(
    "/admin/verification-queue",
    response_model=List[AdminDonationQueueItem]
)
def get_admin_queue(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Retrieve all donations requiring administrative review and approval.
    Authorized for admin role only.
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrative privileges required to access verification queue"
        )
    return get_admin_verification_queue_items(db)


@router.post(
    "/participations/{participation_id}/admin-decision"
)
def admin_make_decision(
    participation_id: int,
    data: AdminDecisionInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Administrator reviews and approves, rejects, or requests clarification.
    Mandatory Stage 2:
      - Admin approval is strictly impossible without prior requester confirmation.
      - Official E-Certificate is ONLY generated after both requester confirmation and admin approval.
    """
    result = admin_process_donation_decision(
        db=db,
        participation_id=participation_id,
        admin_user=current_user,
        decision=data.decision,
        admin_notes=data.admin_notes
    )
    return {
        "status": result["status"],
        "message": result["message"],
        "participation": enrich_participation(db, result["participation"], current_user),
        "certificate_number": result.get("certificate_number")
    }


# --------------------------------------------------
# PARTICIPATION AUDIT TRAIL
# --------------------------------------------------

@router.get(
    "/participations/{participation_id}/audit-trail",
    response_model=List[AuditLogResponse]
)
def get_audit_trail(
    participation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Retrieve chronological audit trail for a donation participation.
    Accessible by donor, requester, or administrator.
    """
    part = db.query(DonationParticipation).filter(DonationParticipation.id == participation_id).first()
    if not part:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Participation record not found")

    req = db.query(BloodRequest).filter(BloodRequest.id == part.request_id).first()
    is_requester = req and req.requester_id == current_user.id
    is_donor = part.donor_user_id == current_user.id
    is_admin = current_user.role == "admin"

    if not (is_requester or is_donor or is_admin):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view audit trail")

    return get_participation_audit_trail(db, participation_id)


# --------------------------------------------------
# ADMIN: REVOKE CERTIFICATE
# --------------------------------------------------

@router.post(
    "/certificates/{certificate_id}/revoke"
)
def revoke_certificate_endpoint(
    certificate_id: int,
    data: CertificateRevokeInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Administrator revokes an issued certificate.
    """
    cert = admin_revoke_certificate(
        db=db,
        certificate_id=certificate_id,
        admin_user=current_user,
        revocation_reason=data.revocation_reason
    )
    return {
        "success": True,
        "message": f"Certificate #{cert.certificate_number} has been revoked.",
        "status": cert.status,
        "revoked_at": cert.revoked_at,
        "reason": cert.revocation_reason
    }


# --------------------------------------------------
# VERIFIER: VERIFY OR REJECT SUBMITTED DONATION
# --------------------------------------------------

@router.post(
    "/participations/{participation_id}/verify"
)
def verify_donation_endpoint(
    participation_id: int,
    data: DonationVerificationInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Requester or authorized verifier confirms or rejects submitted donation details.
    Donors are strictly forbidden from verifying their own donation.
    """
    result = verify_donation(
        db=db,
        participation_id=participation_id,
        verifier_user=current_user,
        outcome=data.outcome,
        units_verified=data.units_verified,
        verification_notes=data.verification_notes
    )
    return {
        "status": result["status"],
        "message": result["message"],
        "participation": enrich_participation(db, result["participation"], current_user)
    }


# --------------------------------------------------
# DONOR: GET DONATION HISTORY
# --------------------------------------------------

@router.get(
    "/history",
    response_model=List[DonationRecordResponse]
)
def get_my_donation_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Retrieve permanent verified donation history for the authenticated donor only.
    """
    records = (
        db.query(DonationRecord)
        .filter(DonationRecord.donor_user_id == current_user.id)
        .order_by(DonationRecord.donation_date.desc(), DonationRecord.id.desc())
        .all()
    )

    enriched = []
    for r in records:
        item = DonationRecordResponse.model_validate(r)
        # Check if certificate exists
        cert = db.query(Certificate).filter(Certificate.donation_record_id == r.id).first()
        if cert:
            item.certificate_id = cert.id
            item.certificate_number = cert.certificate_number
        enriched.append(item)

    return enriched


# --------------------------------------------------
# DONOR: DOWNLOAD E-CERTIFICATE PDF
# --------------------------------------------------

@router.get(
    "/certificates/{certificate_id}/download"
)
def download_certificate_pdf(
    certificate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Authenticated donor downloads their official recognition PDF certificate.
    """
    cert = db.query(Certificate).filter(Certificate.id == certificate_id).first()
    if not cert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certificate not found"
        )

    if cert.donor_user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to download this certificate"
        )

    if cert.status == "REVOKED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This certificate has been revoked and can no longer be downloaded."
        )

    if cert.pdf_path and os.path.exists(cert.pdf_path):
        return FileResponse(
            cert.pdf_path,
            media_type="application/pdf",
            filename=f"BloodLife-Certificate-{cert.certificate_number}.pdf"
        )

    # Stateless production fallback: regenerate PDF dynamically from DB record
    verify_url = f"{settings.primary_frontend_url}/verify-certificate/{cert.verification_code}"
    pdf_bytes = generate_certificate_pdf(cert, verify_url)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="BloodLife-Certificate-{cert.certificate_number}.pdf"'
        }
    )


# --------------------------------------------------
# PUBLIC: VERIFY E-CERTIFICATE AUTHENTICITY
# --------------------------------------------------

@router.get(
    "/certificates/public-verify/{verification_code}",
    response_model=PublicCertificateVerifyResponse
)
def public_verify_certificate(
    verification_code: str,
    db: Session = Depends(get_db)
):
    """
    Secure public verification endpoint.
    Reveals only certificate details intended for public authenticity verification.
    Does not expose private donor phone numbers or exact residential coordinates.
    """
    cert = db.query(Certificate).filter(
        Certificate.verification_code == verification_code.strip()
    ).first()

    if not cert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certificate not found or verification code is invalid."
        )

    is_valid = cert.status != "REVOKED"

    return PublicCertificateVerifyResponse(
        certificate_number=cert.certificate_number,
        verification_code=cert.verification_code,
        donor_name=cert.donor_name,
        donation_date=cert.donation_date,
        hospital_name=cert.hospital_name,
        hospital_location=cert.hospital_location,
        blood_group=cert.blood_group,
        units_donated=getattr(cert, "units_donated", 1) or 1,
        status=cert.status,
        verification_status=cert.verification_status,
        issued_at=cert.issued_at,
        is_valid=is_valid,
        revoked_at=cert.revoked_at,
        revocation_reason=cert.revocation_reason
    )


# --------------------------------------------------
# DEFERRAL POLICY & ELIGIBILITY STATUS
# --------------------------------------------------

@router.get(
    "/deferral-status",
    response_model=DeferralPolicyResponse
)
def get_donor_deferral_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Get current post-donation deferral rules and next eligibility review date for the logged-in donor.
    """
    donor_profile = db.query(DonorProfile).filter(DonorProfile.user_id == current_user.id).first()
    if not donor_profile:
        policy = get_or_create_deferral_policy(db)
        return DeferralPolicyResponse(
            deferral_days=policy.deferral_days,
            description=policy.description,
            next_eligible_date=None,
            is_currently_eligible=True,
            days_remaining=0
        )

    status_data = calculate_donor_eligibility(db, donor_profile)
    return DeferralPolicyResponse(**status_data)


@router.get(
    "/deferral-policy",
    response_model=DeferralPolicyResponse
)
def get_global_deferral_policy(
    db: Session = Depends(get_db)
):
    """
    Public / Authenticated query for global deferral policy.
    """
    policy = get_or_create_deferral_policy(db)
    return DeferralPolicyResponse(
        deferral_days=policy.deferral_days,
        description=policy.description,
        next_eligible_date=None,
        is_currently_eligible=True,
        days_remaining=0
    )


@router.patch(
    "/deferral-policy",
    response_model=DeferralPolicyResponse
)
def update_global_deferral_policy(
    data: DeferralPolicyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Administrator configuration of clinical deferral policy (e.g. 90 days).
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can configure medical deferral policies"
        )

    policy = get_or_create_deferral_policy(db)
    policy.deferral_days = data.deferral_days
    if data.description:
        policy.description = data.description
    policy.updated_by_user_id = current_user.id
    policy.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(policy)

    return DeferralPolicyResponse(
        deferral_days=policy.deferral_days,
        description=policy.description,
        next_eligible_date=None,
        is_currently_eligible=True,
        days_remaining=0
    )
