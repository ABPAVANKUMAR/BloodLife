
from datetime import date, datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    Date,
    DateTime,
    CheckConstraint,
    Text
)

from app.db.database import Base


class User(Base):
    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            "role IN ('donor', 'requester', 'admin')",
            name="check_user_role"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    full_name = Column(String(120), nullable=False)

    email = Column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    hashed_password = Column(String(255), nullable=False)

    role = Column(
        String(20),
        nullable=False,
        default="requester"
    )

    is_active = Column(Boolean, default=True, nullable=False)

    is_verified = Column(Boolean, default=False, nullable=False)
    account_approval_status = Column(String(30), default="PENDING", nullable=False)
    email_admin_approved = Column(Boolean, default=False, nullable=False)
    terms_accepted = Column(Boolean, default=False, nullable=False)
    terms_accepted_at = Column(DateTime(timezone=True), nullable=True)
    terms_version = Column(String(30), nullable=True)

    phone = Column(String(20), nullable=True)
    date_of_birth = Column(Date, nullable=True)
    gender = Column(String(30), nullable=True)
    state = Column(String(100), nullable=True)
    district = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)
    pin_code = Column(String(20), nullable=True)
    registration_ip = Column(String(64), nullable=True)
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    last_failed_login_at = Column(DateTime(timezone=True), nullable=True)

    email_verification_status = Column(
        String(30), default="PENDING_VERIFICATION", nullable=False
    )
    email_verified_at = Column(DateTime(timezone=True), nullable=True)
    email_review_method = Column(String(100), nullable=True)
    email_reviewed_at = Column(DateTime(timezone=True), nullable=True)
    email_reviewed_by = Column(Integer, nullable=True)
    email_review_note = Column(Text, nullable=True)
    registration_reference = Column(String(40), unique=True, index=True, nullable=True)
    profile_completion_status = Column(String(30), default="INCOMPLETE", nullable=False)
    account_information_request = Column(Text, nullable=True)
    account_information_submitted_at = Column(DateTime(timezone=True), nullable=True)
    verification_token = Column(String(255), nullable=True)

    verification_token_expires_at = Column(DateTime(timezone=True), nullable=True)

    verification_sent_at = Column(DateTime(timezone=True), nullable=True)
    verification_resend_count = Column(Integer, default=0, nullable=False)
    verification_resend_window_started_at = Column(DateTime(timezone=True), nullable=True)
    verification_failed_attempts = Column(Integer, default=0, nullable=False)
    last_verification_attempt = Column(DateTime(timezone=True), nullable=True)
    registration_fingerprint = Column(String(64), nullable=True, index=True)
    email_domain_configured = Column(Boolean, nullable=True)

    risk_score = Column(Integer, default=0, nullable=False)
    risk_level = Column(String(30), default="LOW_RISK", nullable=False)
    risk_signals = Column(Text, nullable=True)
    review_status = Column(String(30), default="NOT_REQUIRED", nullable=False)
    flagged_reason = Column(Text, nullable=True)
    confirmed_policy_violations = Column(Integer, default=0, nullable=False)
    fraudulent_request_count = Column(Integer, default=0, nullable=False)
    account_reviewed_at = Column(DateTime(timezone=True), nullable=True)

    reset_token = Column(String(255), nullable=True)

    reset_token_expires_at = Column(DateTime(timezone=True), nullable=True)

    notification_account_updates = Column(Boolean, nullable=False, default=True)
    notification_request_updates = Column(Boolean, nullable=False, default=True)
    notification_match_updates = Column(Boolean, nullable=False, default=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
