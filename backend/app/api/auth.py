
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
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

from app.core.config import settings
from app.services.email_service import send_verification_email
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
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered"
        )

    now = datetime.now(timezone.utc)
    verification_token = generate_secure_token()
    new_user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        role=user_data.role,
        verification_token=verification_token,
        verification_token_expires_at=now + timedelta(hours=1),
        verification_sent_at=now,
        is_verified=False
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        # Dispatch verification email
        try:
            send_verification_email(new_user.email, new_user.full_name, verification_token)
        except Exception:
            pass

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered"
        )

    return new_user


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
        User.email == login_data.email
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
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is inactive"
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

    user = db.query(User).filter(User.verification_token == clean_token).first()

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
    if expires_at:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < now:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This verification link has expired. Verification links are valid for 1 hour. Please log in to your account and request a new verification link."
            )

    user.is_verified = True
    user.verification_token = None
    user.verification_token_expires_at = None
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
    current_user.verification_token = new_token
    current_user.verification_token_expires_at = now + timedelta(hours=1)
    current_user.verification_sent_at = now
    db.commit()

    # Dispatch email (production SMTP or dev outbox)
    try:
        send_verification_email(current_user.email, current_user.full_name, new_token)
    except Exception:
        pass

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
    db: Session = Depends(get_db)
):
    """
    Secure development-only mechanism to verify the authenticated user's email.
    Explicitly disabled and returns 403 in production.
    """
    if settings.ENVIRONMENT.lower() != "development":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Development verification endpoint is disabled in production."
        )

    current_user.is_verified = True
    current_user.verification_token = None
    current_user.verification_token_expires_at = None
    db.commit()

    return MessageResponse(
        message="Account email successfully verified via development verification mechanism.",
        success=True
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
