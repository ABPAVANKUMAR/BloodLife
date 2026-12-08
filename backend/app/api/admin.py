from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.database import get_db, engine
from app.models.user import User
from app.models.donor_profile import DonorProfile
from app.models.blood_request import BloodRequest
from app.models.donation_participation import DonationParticipation
from app.models.donation_record import DonationRecord
from app.models.certificate import Certificate
from app.core.dependencies import get_current_user
from app.scripts.backup_db import perform_database_backup
from app.schemas.donation_lifecycle import (
    AdminDonationQueueItem,
    AdminDecisionInput,
    CertificateRevokeInput,
    AuditLogResponse
)
from app.services.lifecycle_service import (
    get_admin_verification_queue_items,
    admin_process_donation_decision,
    admin_revoke_certificate,
    get_participation_audit_trail,
    upsert_notification
)


class AdminRequestModerateInput(BaseModel):
    action: str = Field(pattern="^(cancel|reopen)$")
    reason: str = Field(min_length=3, max_length=300)

router = APIRouter(
    prefix="/api/admin",
    tags=["Administration"]
)

@router.post("/backup")
def trigger_backup(
    current_user: User = Depends(get_current_user)
):
    """
    Trigger an immediate ACID-compliant database backup archive.
    Authorized for admin role only.
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required to trigger database backups."
        )

    try:
        if engine is not None and engine.dialect.name != "sqlite":
            return {
                "success": True,
                "message": "PostgreSQL cloud database uses automated Point-in-Time Recovery (PITR) and managed snapshots.",
                "backup_file": "managed-postgresql-pitr"
            }
        backup_path = perform_database_backup()
        return {
            "success": True,
            "message": "Database backup created successfully.",
            "backup_file": backup_path
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Backup operation failed: {str(exc)}"
        )


# --------------------------------------------------
# DONATION VERIFICATION QUEUE (Requirement 3)
# --------------------------------------------------

@router.get(
    "/donation-verifications",
    response_model=List[AdminDonationQueueItem]
)
def get_donation_verification_queue(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieve all donations awaiting admin review and approval.
    Displays donor info, requester confirmation, discrepancies, and timestamps.
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required to view the donation verification queue."
        )
    return get_admin_verification_queue_items(db)


@router.post(
    "/donation-verifications/{participation_id}/decision"
)
def submit_admin_decision(
    participation_id: int,
    data: AdminDecisionInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Admin actions:
      1. APPROVE DONATION (Generates official e-certificate; requires requester confirmation)
      2. REJECT DONATION
      3. REQUEST CLARIFICATION
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required to process donation approvals."
        )

    return admin_process_donation_decision(
        db=db,
        participation_id=participation_id,
        admin_user=current_user,
        decision=data.decision,
        admin_notes=data.admin_notes
    )


@router.get(
    "/donation-verifications/{participation_id}/audit-trail",
    response_model=List[AuditLogResponse]
)
def get_donation_audit_trail(
    participation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    View complete chronological audit log for a donation record.
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required to inspect audit logs."
        )
    return get_participation_audit_trail(db, participation_id)


@router.post(
    "/certificates/{certificate_id}/revoke"
)
def revoke_certificate_admin(
    certificate_id: int,
    data: CertificateRevokeInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Authorized administrator revokes an issued certificate.
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required to revoke certificates."
        )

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
# ADMIN OVERVIEW & REQUEST MODERATION
# --------------------------------------------------

@router.get("/overview")
def get_admin_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Platform statistics for the Admin Dashboard (without exposing private PII).
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required to view platform statistics."
        )

    total_users = db.query(User).filter(User.is_active.is_(True)).count()
    total_donors = db.query(DonorProfile).count()
    available_donors = db.query(DonorProfile).filter(DonorProfile.is_available.is_(True)).count()

    total_requests = db.query(BloodRequest).count()
    open_requests = db.query(BloodRequest).filter(BloodRequest.status == "open").count()
    matched_requests = db.query(BloodRequest).filter(BloodRequest.status == "matched").count()
    fulfilled_requests = db.query(BloodRequest).filter(BloodRequest.status == "fulfilled").count()
    cancelled_requests = db.query(BloodRequest).filter(BloodRequest.status == "cancelled").count()

    pending_participations = db.query(DonationParticipation).filter(DonationParticipation.status == "PENDING").count()
    accepted_participations = db.query(DonationParticipation).filter(
        DonationParticipation.status.in_(["ACCEPTED", "DONATION_REPORTED", "REQUESTER_CONFIRMED", "VERIFICATION_PENDING"])
    ).count()
    pending_verifications = db.query(DonationParticipation).filter(
        DonationParticipation.status.in_(["DONATION_REPORTED", "REQUESTER_CONFIRMED", "CLARIFICATION_REQUIRED", "VERIFICATION_PENDING"])
    ).count()

    completed_donations = db.query(DonationRecord).count()
    issued_certificates = db.query(Certificate).filter(Certificate.status == "ISSUED").count()
    revoked_certificates = db.query(Certificate).filter(Certificate.status == "REVOKED").count()

    return {
        "total_users": total_users,
        "total_donors": total_donors,
        "available_donors": available_donors,
        "total_requests": total_requests,
        "open_requests": open_requests,
        "matched_requests": matched_requests,
        "fulfilled_requests": fulfilled_requests,
        "cancelled_requests": cancelled_requests,
        "pending_participations": pending_participations,
        "accepted_participations": accepted_participations,
        "pending_verifications": pending_verifications,
        "completed_donations": completed_donations,
        "issued_certificates": issued_certificates,
        "revoked_certificates": revoked_certificates,
    }


@router.get("/requests")
def list_requests_for_admin(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List blood requests for admin moderation (privacy-safe: hides private phones).
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required to moderate blood requests."
        )

    requests = (
        db.query(BloodRequest)
        .order_by(BloodRequest.created_at.desc())
        .limit(100)
        .all()
    )

    items = []
    for req in requests:
        requester = db.query(User).filter(User.id == req.requester_id).first()
        accepted_count = db.query(DonationParticipation).filter(
            DonationParticipation.request_id == req.id,
            DonationParticipation.status.in_(["ACCEPTED", "DONATION_REPORTED", "REQUESTER_CONFIRMED", "COMPLETED"])
        ).count()
        pending_count = db.query(DonationParticipation).filter(
            DonationParticipation.request_id == req.id,
            DonationParticipation.status == "PENDING"
        ).count()
        items.append({
            "id": req.id,
            "requester_id": req.requester_id,
            "requester_name": requester.full_name if requester else f"Requester #{req.requester_id}",
            "blood_group": req.blood_group,
            "units_required": req.units_required,
            "units_fulfilled": getattr(req, "units_fulfilled", 0) or 0,
            "hospital_name": req.hospital_name,
            "city": req.city,
            "locality": req.locality,
            "urgency": req.urgency,
            "status": req.status,
            "accepted_count": accepted_count,
            "pending_count": pending_count,
            "created_at": req.created_at,
        })
    return items


@router.patch("/requests/{request_id}/moderate")
def moderate_blood_request(
    request_id: int,
    data: AdminRequestModerateInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Admin moderation action to cancel inappropriate/spam requests or reopen cancelled ones.
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required to moderate requests."
        )

    req = db.query(BloodRequest).filter(BloodRequest.id == request_id).first()
    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Blood request not found."
        )

    now_utc = datetime.now(timezone.utc)
    if data.action == "cancel":
        if req.status == "fulfilled":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot cancel an already fulfilled blood request."
            )
        req.status = "cancelled"
        req.updated_at = now_utc
        db.query(DonationParticipation).filter(
            DonationParticipation.request_id == req.id,
            DonationParticipation.status == "PENDING"
        ).update({
            DonationParticipation.status: "CANCELLED",
            DonationParticipation.cancelled_at: now_utc
        })
        upsert_notification(
            db=db,
            recipient_user_id=req.requester_id,
            request_id=req.id,
            notification_type="admin_request_moderated",
            title=f"Request #{req.id} Closed by Moderation",
            message=f"Administrator closed blood request #{req.id}. Reason: {data.reason.strip()}"
        )
    else:
        req.status = "open"
        req.updated_at = now_utc

    db.commit()
    db.refresh(req)
    return {
        "success": True,
        "request_id": req.id,
        "status": req.status,
        "message": f"Blood request #{req.id} updated to {req.status}."
    }
