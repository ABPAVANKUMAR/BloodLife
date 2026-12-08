from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    DateTime,
    ForeignKey
)
from app.db.database import Base


class Certificate(Base):
    __tablename__ = "certificates"

    id = Column(Integer, primary_key=True, index=True)

    certificate_number = Column(
        String(50),
        unique=True,
        nullable=False,
        index=True
    )

    verification_code = Column(
        String(64),
        unique=True,
        nullable=False,
        index=True
    )

    donation_record_id = Column(
        Integer,
        ForeignKey("donation_records.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )

    donor_user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    donor_name = Column(String(120), nullable=False)
    donation_date = Column(Date, nullable=False)
    hospital_name = Column(String(200), nullable=False)
    hospital_location = Column(String(200), nullable=False)
    blood_group = Column(String(5), nullable=True)
    units_donated = Column(Integer, default=1, nullable=False)

    # Status: NOT_ISSUED, ISSUED, REVOKED
    status = Column(String(20), default="ISSUED", nullable=False, index=True)
    verification_status = Column(String(20), default="VERIFIED", nullable=False)

    issued_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    pdf_path = Column(String(300), nullable=True)

    # Revocation tracking
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    revoked_by_user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )
    revocation_reason = Column(String(500), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
