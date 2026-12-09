
from datetime import datetime, timedelta, timezone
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
    generate_secure_token
)

from app.services.email_service import (
    send_password_reset_email,
    send_verification_email,
)
from app.core.config import settings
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
    existing_user = db.query(User).filter(
        func.lower(User.email) == user_data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Registration could not be completed with the provided details."
        )

    now = datetime.now(timezone.utc)
    verification_token = generate_secure_token()
    fingerprint = registration_fingerprint(
        request.client.host if request.client else None
    )
    recent_registrations = recent_registration_count(db, fingerprint)
    new_user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        role=user_data.role,
        email_verification_status="PENDING_VERIFICATION",
        verification_token=verification_token_hash(verification_token),
        verification_token_expires_at=now + timedelta(hours=1),
        verification_sent_at=now,
        is_verified=False,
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

    delivery = send_verification_email(new_user.email, new_user.full_name, verification_token)
    if not delivery.get("delivered"):
        if delivery.get("mode") == "smtp_unconfigured":
            detail = "Account created but email verification could not be sent: SMTP is not configured. Configure SMTP_HOST, SMTP_USER, and SMTP_PASSWORD, then sign in and request a new verification email."
        else:
            detail = "Account created but email verification could not be delivered. Please sign in later and request a new verification email."
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )

    delivery_message = (
        "Account created. SMTP is not configured; verification is available in the local development outbox."
        if delivery.get("mode") == "dev_outbox"
        else "Account created. A verification link has been sent to your email address."
    )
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
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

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
    if settings.ENVIRONMENT.lower() == "production" and not all((
        settings.SMTP_HOST,
        settings.SMTP_USER,
        settings.SMTP_PASSWORD,
    )):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Password reset email is unavailable because SMTP is not configured. Please contact support.",
        )

    user = db.query(User).filter(User.email == data.email).first()

    # Always return success message to prevent user enumeration
    if not user:
        return MessageResponse(
            message="If an account with that email exists, password reset instructions have been dispatched.",
            success=True
        )

    token = generate_secure_token()
    user.reset_token = token
    user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
    db.commit()

    delivery = send_password_reset_email(user.email, user.full_name, token)
    if not delivery.get("delivered"):
        detail = (
            "Password reset email could not be delivered. Please try again later."
            if delivery.get("mode") != "smtp_unconfigured"
            else "Password reset email is unavailable because SMTP is not configured. Please contact support."
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )

    return MessageResponse(
        message="If an account with that email exists, password reset instructions have been dispatched to your email address.",
        success=True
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
    now = datetime.now(timezone.utc)
    user = db.query(User).filter(
        User.reset_token == data.token,
        User.reset_token_expires_at > now
    ).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token."
        )

    user.hashed_password = hash_password(data.new_password)
    user.reset_token = None
    user.reset_token_expires_at = None
    db.commit()

    return MessageResponse(
        message="Password has been successfully updated. You may now log in with your new credentials.",
        success=True
    )


# --------------------------------------------------
# VERIFY EMAIL
# --------------------------------------------------

@router.get(
    "/verify-email",
    response_model=MessageResponse
)
def verify_email(
    token: str = Query(..., description="Email verification token"),
    db: Session = Depends(get_db)
):
    clean_token = token.strip()
    if not clean_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No verification token was provided."
        )

    token_digest = verification_token_hash(clean_token)
    user = db.query(User).filter(User.verification_token == token_digest).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This verification link is invalid or has already been used. Please log in and request a new link if your account is unverified."
        )

    if user.is_verified:
        return MessageResponse(
            message="Your email address is already verified. You can proceed to use BloodLife.",
            success=True
        )

    now = datetime.now(timezone.utc)
    expires_at = user.verification_token_expires_at
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if not expires_at or expires_at < now:
        user.verification_failed_attempts = (user.verification_failed_attempts or 0) + 1
        user.last_verification_attempt = now
        update_user_risk(user)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This verification link has expired. Verification links are valid for 1 hour. Please log in to your account and request a new verification link."
        )

    user.is_verified = True
    user.email_verification_status = "VERIFIED"
    user.email_verified_at = now
    user.last_verification_attempt = now
    user.verification_token = None
    user.verification_token_expires_at = None
    update_user_risk(user)
    db.commit()

    return MessageResponse(
        message="Email address successfully verified! Your BloodLife account is fully confirmed.",
        success=True
    )


# --------------------------------------------------
# RESEND EMAIL VERIFICATION (COOLDOWN & RATE LIMITED)
# --------------------------------------------------

@router.post(
    "/resend-verification",
    response_model=MessageResponse
)
def resend_verification(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.is_verified:
        return MessageResponse(
            message="Your account is already verified.",
            success=True
        )

    now = datetime.now(timezone.utc)
    window_started_at = current_user.verification_resend_window_started_at
    if window_started_at and window_started_at.tzinfo is None:
        window_started_at = window_started_at.replace(tzinfo=timezone.utc)
    if not window_started_at or (now - window_started_at).total_seconds() >= 86400:
        current_user.verification_resend_window_started_at = now
        current_user.verification_resend_count = 0
    if (current_user.verification_resend_count or 0) >= 5:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Daily verification email limit reached. Please try again later.",
            headers={"Retry-After": "86400"},
        )

    # 60-second resend cooldown check
    if current_user.verification_sent_at:
        sent_at = current_user.verification_sent_at
        if sent_at.tzinfo is None:
            sent_at = sent_at.replace(tzinfo=timezone.utc)
        elapsed = (now - sent_at).total_seconds()
        if elapsed < 60:
            remaining = int(60 - elapsed) + 1
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Please wait {remaining} seconds before requesting another verification email.",
                headers={"Retry-After": str(remaining)}
            )

    new_token = generate_secure_token()
    current_user.verification_token = verification_token_hash(new_token)
    current_user.verification_token_expires_at = now + timedelta(hours=1)
    current_user.verification_sent_at = now
    current_user.verification_resend_count = (current_user.verification_resend_count or 0) + 1
    db.commit()

    delivery = send_verification_email(current_user.email, current_user.full_name, new_token)
    if not delivery.get("delivered"):
        detail = (
            "SMTP is not configured. Configure SMTP_HOST, SMTP_USER, and SMTP_PASSWORD before requesting verification."
            if delivery.get("mode") == "smtp_unconfigured"
            else "Verification email could not be delivered. Please try again later."
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )

    return MessageResponse(
        message="A verification link has been sent to your email address. Please check your inbox and click the link to verify your account.",
        success=True
    )


# --------------------------------------------------
# SECURE DEVELOPMENT-ONLY VERIFICATION MECHANISM
# --------------------------------------------------

@router.post(
    "/dev-verify",
    response_model=MessageResponse
)
def dev_verify_current_user(
    current_user: User = Depends(get_current_user),
):
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Email verification requires using the secure link sent to your registered email address.",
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
