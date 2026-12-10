from datetime import datetime, timedelta, timezone
import json
from typing import List, Optional, Literal
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.db.database import get_db, engine
from app.models.user import User
from app.models.donor_profile import DonorProfile
from app.models.blood_request import BloodRequest
from app.models.donation_participation import DonationParticipation
from app.models.donation_record import DonationRecord
from app.models.certificate import Certificate
from app.models.account_audit_log import AccountAuditLog
from app.core.dependencies import get_current_user
from app.services.account_risk_service import update_user_risk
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


class AccountReviewDecisionInput(BaseModel):
    action: Literal[
        "approve", "reject", "suspend", "restore", "flag",
        "confirm_fraud", "confirm_violation",
    ]
    reason: str = Field(min_length=3, max_length=500)

    @field_validator("reason")
    @classmethod
    def require_nonblank_reason(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 3:
            raise ValueError("A meaningful reason is required.")
        return normalized


router = APIRouter(
    prefix="/api/admin",
    tags=["Administration"]
)


def require_admin(user: User) -> None:
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required.",
        )


@router.get("/accounts/review-summary")
def get_account_review_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(current_user)
    accounts = db.query(User).filter(User.role.in_(["donor", "requester"]))
    users = accounts.all()
    domains = set()
    disposable_count = 0
    for user in users:
        domain = user.email.rsplit("@", 1)[-1].lower()
        try:
            signals = json.loads(user.risk_signals or "[]")
        except (TypeError, json.JSONDecodeError):
            signals = []
        if "disposable_email_domain" in signals:
            disposable_count += 1
            domains.add(domain)
        if any(
            signal in signals
            for signal in (
                "unusual_email_domain_pattern",
                "email_domain_not_configured_for_delivery",
            )
        ):
            domains.add(domain)

    return {
        "total_registered_accounts": accounts.count(),
        "pending_approvals": accounts.filter(User.account_approval_status == "PENDING").count(),
        "approved_accounts": accounts.filter(User.account_approval_status == "APPROVED").count(),
        "rejected_accounts": accounts.filter(User.account_approval_status == "REJECTED").count(),
        "suspended_accounts": accounts.filter(User.account_approval_status == "SUSPENDED").count(),
        "donor_count": accounts.filter(User.role == "donor").count(),
        "requester_count": accounts.filter(User.role == "requester").count(),
        "fraud_alerts": accounts.filter(
            (User.risk_score >= 20) | (User.review_status == "UNDER_ADMIN_REVIEW")
        ).count(),
        "verified_accounts": accounts.filter(User.is_verified.is_(True)).count(),
        "unverified_accounts": accounts.filter(User.is_verified.is_(False)).count(),
        "under_review": accounts.filter(User.review_status == "UNDER_ADMIN_REVIEW").count(),
        "suspicious_email_domains": sorted(domains),
        "disposable_email_registrations": disposable_count,
        "repeated_failed_verification_attempts": accounts.filter(
            User.verification_failed_attempts >= 3
        ).count(),
        "flagged_donor_accounts": accounts.filter(
            User.role == "donor",
            (User.risk_score >= 20) | (User.review_status == "UNDER_ADMIN_REVIEW"),
        ).count(),
        "flagged_requester_accounts": accounts.filter(
            User.role == "requester",
            (User.risk_score >= 20) | (User.review_status == "UNDER_ADMIN_REVIEW"),
        ).count(),
        "confirmed_fraudulent_accounts": accounts.filter(
            User.fraudulent_request_count > 0
        ).count(),
        "suspended_accounts": accounts.filter(
            (User.review_status == "SUSPENDED") | (User.is_active.is_(False))
        ).count(),
    }


@router.get("/accounts/review-queue")
def get_account_review_queue(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    status_filter: Optional[str] = None,
    flagged: Optional[bool] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=250),
):
    require_admin(current_user)
    query = db.query(User).filter(User.role.in_(["donor", "requester"]))
    if status_filter:
        normalized = status_filter.upper()
        query = query.filter(
            User.account_approval_status == normalized
            if hasattr(User, "account_approval_status")
            else User.review_status == normalized
        )
    if flagged:
        query = query.filter(
            (User.risk_score >= 20) | (User.review_status == "UNDER_ADMIN_REVIEW")
        )
    users = (
        query
        .order_by(User.risk_score.desc(), User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return [
        {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
            "is_active": user.is_active,
            "is_verified": user.is_verified,
            "email_verification_status": user.email_verification_status,
            "email_verified_at": user.email_verified_at,
            "risk_score": user.risk_score,
            "risk_level": user.risk_level,
            "risk_signals": json.loads(user.risk_signals or "[]"),
            "review_status": user.review_status,
            "flagged_reason": user.flagged_reason,
            "verification_failed_attempts": user.verification_failed_attempts,
            "created_at": user.created_at,
            "account_reviewed_at": user.account_reviewed_at,
            "account_approval_status": getattr(user, "account_approval_status", "PENDING"),
            "email_admin_approved": getattr(user, "email_admin_approved", False),
            "phone": user.phone,
            "date_of_birth": user.date_of_birth,
            "gender": user.gender,
            "state": user.state,
            "district": user.district,
            "city": user.city,
            "pin_code": user.pin_code,
            "terms_accepted": user.terms_accepted,
            "terms_accepted_at": user.terms_accepted_at,
            "terms_version": user.terms_version,
            "created_at": user.created_at,
        }
        for user in users
    ]


@router.post("/accounts/{user_id}/review")
def review_account(
    user_id: int,
    data: AccountReviewDecisionInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(current_user)
    user = db.query(User).filter(
        User.id == user_id,
        User.role.in_(["donor", "requester"]),
    ).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found.")

    now = datetime.now(timezone.utc)
    action = data.action
    if action == "approve":
        user.review_status = "APPROVED"
        user.account_approval_status = "APPROVED"
        user.email_admin_approved = True
        user.is_active = True
        user.is_verified = False
        user.email_verification_status = "ADMIN_APPROVED"
        user.account_reviewed_at = now
        user.flagged_reason = None
        update_user_risk(user)
    elif action == "reject":
        user.review_status = "REJECTED"
        user.account_approval_status = "REJECTED"
        user.email_admin_approved = False
        user.is_active = False
        user.account_reviewed_at = now
        user.flagged_reason = data.reason.strip()
    elif action == "suspend":
        user.review_status = "SUSPENDED"
        user.account_approval_status = "SUSPENDED"
        user.email_admin_approved = False
        user.risk_level = "SUSPENDED"
        user.is_active = False
        user.account_reviewed_at = now
        user.flagged_reason = data.reason.strip()
    elif action == "flag":
        user.review_status = "UNDER_ADMIN_REVIEW"
        user.account_reviewed_at = now
        user.flagged_reason = data.reason.strip()
        update_user_risk(user)
    elif action == "confirm_fraud":
        user.fraudulent_request_count = (user.fraudulent_request_count or 0) + 1
        user.review_status = "SUSPENDED"
        user.account_approval_status = "SUSPENDED"
        user.email_admin_approved = False
        user.is_active = False
        user.account_reviewed_at = now
        user.flagged_reason = data.reason.strip()
        update_user_risk(user)
    elif action == "confirm_violation":
        user.confirmed_policy_violations = (user.confirmed_policy_violations or 0) + 1
        user.review_status = "NOT_REQUIRED"
        user.account_reviewed_at = now
        user.flagged_reason = data.reason.strip()
        update_user_risk(user)
    else:
        user.is_active = True
        user.review_status = "APPROVED"
        user.account_approval_status = "APPROVED"
        user.email_admin_approved = True
        user.account_reviewed_at = now
        user.flagged_reason = None
        update_user_risk(user)

    db.add(AccountAuditLog(
        actor_user_id=current_user.id,
        target_user_id=user.id,
        action=action.upper(),
        reason=data.reason.strip(),
        created_at=now,
    ))
    db.commit()
    db.refresh(user)

    return {
        "success": True,
        "user_id": user.id,
        "action": action,
        "is_verified": user.is_verified,
        "is_active": user.is_active,
        "risk_level": user.risk_level,
        "review_status": user.review_status,
        "notification_delivery": None,
    }


@router.get("/accounts/{user_id}/audit")
def get_account_audit_history(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(current_user)
    return (
        db.query(AccountAuditLog)
        .filter(AccountAuditLog.target_user_id == user_id)
        .order_by(AccountAuditLog.created_at.desc())
        .all()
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
