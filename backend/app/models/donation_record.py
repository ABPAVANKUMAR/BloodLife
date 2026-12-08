from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    DateTime,
    Boolean,
    ForeignKey,
    CheckConstraint
)
from app.db.database import Base


class DonationRecord(Base):
    __tablename__ = "donation_records"

    __table_args__ = (
        CheckConstraint(
            "units_donated > 0",
            name="check_units_donated"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    participation_id = Column(
        Integer,
        ForeignKey("donation_participations.id", ondelete="SET NULL"),
        unique=True,
        nullable=True
    )

    request_id = Column(
        Integer,
        ForeignKey("blood_requests.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    donor_id = Column(
        Integer,
        ForeignKey("donor_profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    donor_user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    donor_name = Column(String(120), nullable=False)
    blood_group = Column(String(5), nullable=False)
    units_donated = Column(Integer, nullable=False, default=1)
    donation_date = Column(Date, nullable=False, index=True)
    hospital_name = Column(String(200), nullable=False)
    hospital_location = Column(String(200), nullable=False)

    verification_status = Column(String(20), nullable=False, default="VERIFIED")
    verifier_user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )
    verifier_name = Column(String(120), nullable=False)
    verifier_role = Column(String(50), nullable=False)
    verification_timestamp = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    verification_notes = Column(String(500), nullable=True)

    certificate_issued = Column(Boolean, default=False, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
