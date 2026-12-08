from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey
)
from app.db.database import Base


class DonationAuditLog(Base):
    __tablename__ = "donation_audit_logs"

    id = Column(Integer, primary_key=True, index=True)

    participation_id = Column(
        Integer,
        ForeignKey("donation_participations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    request_id = Column(
        Integer,
        ForeignKey("blood_requests.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    performed_by_user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    performed_by_name = Column(String(120), nullable=False)
    performed_by_role = Column(String(50), nullable=False)

    action = Column(String(50), nullable=False, index=True)
    # actions: DONATION_REPORTED, REQUESTER_CONFIRMED, REQUESTER_REJECTED, ADMIN_APPROVED, ADMIN_REJECTED, CLARIFICATION_REQUESTED, CERTIFICATE_ISSUED, CERTIFICATE_REVOKED

    decision = Column(String(50), nullable=True)
    reason_or_notes = Column(String(500), nullable=True)

    previous_status = Column(String(50), nullable=True)
    updated_status = Column(String(50), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )
