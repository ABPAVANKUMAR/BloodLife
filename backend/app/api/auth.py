
from datetime import datetime, timezone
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

from app.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    RegisterResponse,
    TokenResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    AccountDeleteRequest,
    MessageResponse
)

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    revoke_token,
)

from app.services.account_risk_service import (
    domain_can_receive_email,
    recent_registration_count,
    registration_fingerprint,
    update_user_risk,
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
        email_verification_status="ADMIN_APPROVAL_REQUIRED",
        is_verified=False,
        is_active=False,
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
    }


# --------------------------------------------------
# LOGIN USER
# --------------------------------------------------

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
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Password reset by email is unavailable. Please contact an administrator.",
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
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Password reset by email is unavailable. Please contact an administrator.",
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
