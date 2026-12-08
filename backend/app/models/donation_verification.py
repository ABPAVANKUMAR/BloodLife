from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    CheckConstraint
)
from app.db.database import Base


class DonationVerification(Base):
    __tablename__ = "donation_verifications"

    __table_args__ = (
        CheckConstraint(
            "outcome IN ('VERIFIED', 'REJECTED')",
            name="check_verification_outcome"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    participation_id = Column(
        Integer,
        ForeignKey("donation_participations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    verifier_user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    outcome = Column(String(20), nullable=False)
    units_verified = Column(Integer, nullable=False, default=1)
    verification_notes = Column(String(500), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
