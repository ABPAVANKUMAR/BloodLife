
from datetime import datetime, timedelta, timezone
import re
import secrets
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.db.database import get_db
from app.models.user import User
from app.models.donor_profile import DonorProfile
from app.models.notification import Notification
from app.models.wbc_record import WBCRecord
from app.models.donation_participation import DonationParticipation
from app.models.account_audit_log import AccountAuditLog

from app.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    RegisterResponse,
    TokenResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    AccountDeleteRequest,
    MessageResponse,
    InformationSubmissionRequest,
)

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    revoke_token,
    decode_access_token,
    is_token_revoked,
)

from app.services.account_risk_service import (
    domain_can_receive_email,
    recent_registration_count,
    registration_fingerprint,
    update_user_risk,
    verification_token_hash,
)
from app.core.dependencies import get_current_user

bearer_scheme = HTTPBearer(auto_error=False)

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


# --------------------------------------------------
# REGISTER USER
# --------------------------------------------------

@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserRegister,
    request: Request,
    db: Session = Depends(get_db)
):
    if not user_data.terms_accepted:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="You must accept the Terms and Conditions and Privacy Policy to register.",
        )
    existing_user = db.query(User).filter(
        func.lower(User.email) == user_data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Registration could not be completed with the provided details."
        )

    if user_data.phone:
        phone_owner = db.query(User).filter(User.phone == user_data.phone.strip()).first()
        if phone_owner:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Registration could not be completed with the provided details.",
            )
        profile_owner = db.query(DonorProfile).filter(
            DonorProfile.phone == user_data.phone.strip()
        ).first()
        if profile_owner:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Registration could not be completed with the provided details.",
            )

    now = datetime.now(timezone.utc)
    registration_reference = f"BL-{secrets.token_hex(16).upper()}"
    fingerprint = registration_fingerprint(
        request.client.host if request.client else None
    )
    recent_registrations = recent_registration_count(db, fingerprint)
    new_user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        role=user_data.role,
        account_approval_status="PENDING",
        email_admin_approved=False,
        email_verification_status="NOT_REVIEWED",
        is_verified=False,
        is_active=False,
        registration_reference=registration_reference,
        profile_completion_status="PENDING_REVIEW",
        terms_accepted=True,
        terms_accepted_at=now,
        terms_version=user_data.terms_version,
        phone=user_data.phone,
        date_of_birth=user_data.date_of_birth,
        gender=user_data.gender,
        state=user_data.state,
        district=user_data.district,
        city=user_data.city,
        pin_code=user_data.pin_code,
        registration_ip=request.client.host if request.client else None,
        registration_fingerprint=fingerprint,
    )
    mail_domain_configured = domain_can_receive_email(user_data.email)
    update_user_risk(
        new_user,
        recent_same_fingerprint=recent_registrations,
        mail_domain_configured=mail_domain_configured,
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Registration could not be completed with the provided details."
        )

    # Internal admin notification: no email or third-party delivery is used.
    admins = db.query(User).filter(User.role == "admin", User.is_active.is_(True)).all()
    for admin in admins:
        existing = db.query(Notification).filter(
            Notification.recipient_user_id == admin.id,
            Notification.request_id.is_(None),
            Notification.notification_type == "account_application",
            Notification.title == f"New account application {registration_reference}",
        ).first()
        if not existing:
            db.add(Notification(
                recipient_user_id=admin.id,
                request_id=None,
                notification_type="account_application",
                title=f"New account application {registration_reference}",
                message=f"{new_user.full_name} submitted a {new_user.role} registration for administrator review.",
                is_read=False,
            ))
    db.commit()

    delivery_message = "Registration submitted. Your account is awaiting administrator approval."
    return {
        "id": new_user.id,
        "full_name": new_user.full_name,
        "email": new_user.email,
        "role": new_user.role,
        "is_active": new_user.is_active,
        "is_verified": new_user.is_verified,
        "email_verification_status": new_user.email_verification_status,
        "email_verified_at": new_user.email_verified_at,
        "risk_score": new_user.risk_score,
        "risk_level": new_user.risk_level,
        "review_status": new_user.review_status,
        "verification_message": delivery_message,
        "account_approval_status": new_user.account_approval_status,
        "email_admin_approved": new_user.email_admin_approved,
        "registration_reference": new_user.registration_reference,
        "created_at": new_user.created_at,
        "profile_completion_status": new_user.profile_completion_status,
    }


# --------------------------------------------------
# LOGIN USER
# --------------------------------------------------

@router.get("/account-status/{registration_reference}")
def get_registration_status(registration_reference: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(
        User.registration_reference == registration_reference.strip().upper()
    ).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Registration reference was not found.",
        )
    return {
        "registration_reference": user.registration_reference,
        "submitted_at": user.created_at,
        "account_type": user.role,
        "account_status": user.account_approval_status,
        "email_review_status": user.email_verification_status,
        "profile_completion_status": user.profile_completion_status,
        "information_request": user.account_information_request,
        "rejection_reason": user.flagged_reason if user.account_approval_status == "REJECTED" else None,
    }


@router.post("/submit-information")
def submit_requested_information(
    data: InformationSubmissionRequest,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    if credentials is not None:
        if credentials.scheme.lower() != "bearer" or is_token_revoked(credentials.credentials):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
        try:
            payload = decode_access_token(credentials.credentials)
            user_id = int(payload.get("sub"))
        except Exception:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired access token")
        user = db.query(User).filter(User.id == user_id).first()
    else:
        registration_reference = (data.registration_reference or "").strip().upper()
        if not re.fullmatch(r"BL-[A-F0-9]{32}", registration_reference):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="A valid registration reference is required")
        user = db.query(User).filter(User.registration_reference == registration_reference).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    if user.profile_completion_status != "NEEDS_INFORMATION":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="There is no outstanding information request for this account.")
    user.profile_completion_status = "SUBMITTED"
    user.account_information_submitted_at = datetime.now(timezone.utc)
    db.add(AccountAuditLog(
        actor_user_id=user.id,
        target_user_id=user.id,
        action="INFORMATION_SUBMITTED",
        reason=data.information.strip(),
        created_at=datetime.now(timezone.utc),
    ))
    db.commit()
    return {"success": True, "message": "The additional information was submitted for review."}


@router.post(
    "/login",
    response_model=TokenResponse
)
def login_user(
    login_data: UserLogin,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        func.lower(User.email) == login_data.email
    ).first()

    if not user or not verify_password(
        login_data.password,
        user.hashed_password
    ):
        if user:
            user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
            user.last_failed_login_at = datetime.now(timezone.utc)
            update_user_risk(user)
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    approval_status = getattr(user, "account_approval_status", None) or (
        "APPROVED" if user.role == "admin" else "PENDING"
    )
    if approval_status == "PENDING":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is awaiting administrator approval.",
        )
    if approval_status == "REJECTED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account registration was rejected.",
        )
    if approval_status == "SUSPENDED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been suspended.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your account is inactive.",
        )

    user.failed_login_attempts = 0
    db.commit()
    token = create_access_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user
    }


# --------------------------------------------------
# GET CURRENT USER PROFILE
# JWT AUTHENTICATION REQUIRED
# --------------------------------------------------

@router.get(
    "/me",
    response_model=UserResponse
)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user


# --------------------------------------------------
# LOGOUT USER (TOKEN REVOCATION)
# --------------------------------------------------

@router.post(
    "/logout",
    response_model=MessageResponse
)
def logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user)
):
    if credentials and credentials.credentials:
        revoke_token(credentials.credentials)

    return MessageResponse(
        message="Logged out successfully and access session terminated.",
        success=True
    )


# --------------------------------------------------
# FORGOT PASSWORD
# --------------------------------------------------

@router.post(
    "/forgot-password",
    response_model=MessageResponse
)
def forgot_password(
    data: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    normalized_email = data.email.strip().lower()
    user = db.query(User).filter(func.lower(User.email) == normalized_email).first()
    if user:
        now = datetime.now(timezone.utc)
        db.add(AccountAuditLog(
            actor_user_id=0,
            target_user_id=user.id,
            action="RECOVERY_REQUESTED",
            reason="Administrator-assisted password recovery requested. No email was sent.",
            created_at=now,
        ))
        admins = db.query(User).filter(User.role == "admin", User.is_active.is_(True)).all()
        for admin in admins:
            db.add(Notification(
                recipient_user_id=admin.id,
                request_id=None,
                notification_type="recovery_request",
                title=f"Password recovery request - {user.registration_reference or user.email}",
                message="A registered account requested administrator-assisted password recovery.",
                is_read=False,
            ))
        db.commit()
    return MessageResponse(
        message="Your recovery request was recorded for administrator review. BloodLife does not send password-reset email.",
        success=True,
    )


# --------------------------------------------------
# RESET PASSWORD
# --------------------------------------------------

@router.post(
    "/reset-password",
    response_model=MessageResponse
)
def reset_password(
    data: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    token_hash = verification_token_hash(data.token)
    user = db.query(User).filter(User.reset_token == token_hash).first()
    now = datetime.now(timezone.utc)
    if not user or not user.reset_token_expires_at or user.reset_token_expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset token is invalid or has expired.",
        )
    user.hashed_password = hash_password(data.new_password)
    user.reset_token = None
    user.reset_token_expires_at = None
    user.failed_login_attempts = 0
    user.last_failed_login_at = None
    db.commit()
    return MessageResponse(
        message="Your password was reset securely. This reset link cannot be reused.",
        success=True,
    )


# --------------------------------------------------
# ACCOUNT DELETION (TENANT ISOLATION & PRIVACY)
# --------------------------------------------------

@router.delete(
    "/me",
    response_model=MessageResponse
)
def delete_my_account(
    confirm_phrase: str = Query(..., description="Must be 'DELETE' to confirm account erasure"),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if confirm_phrase != "DELETE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Confirmation phrase must exactly equal 'DELETE' to confirm account erasure."
        )

    user_id = current_user.id

    try:
        # Delete user's notifications
        db.query(Notification).filter(Notification.recipient_user_id == user_id).delete()

        # Delete user's WBC records
        db.query(WBCRecord).filter(WBCRecord.user_id == user_id).delete()

        # Delete pending / declined participations for this donor
        db.query(DonationParticipation).filter(
            DonationParticipation.donor_user_id == user_id,
            DonationParticipation.status.in_(["PENDING", "DECLINED"])
        ).delete(synchronize_session=False)

        # Delete donor profile if exists
        db.query(DonorProfile).filter(DonorProfile.user_id == user_id).delete()

        # Revoke the active auth token
        if credentials and credentials.credentials:
            revoke_token(credentials.credentials)

        # Delete the user record
        db.delete(current_user)
        db.commit()

        return MessageResponse(
            message="Your BloodLife account and private health records have been permanently erased.",
            success=True
        )
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete account: {str(exc)}"
        )
