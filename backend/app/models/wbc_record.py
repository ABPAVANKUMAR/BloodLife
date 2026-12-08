from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Date,
    DateTime,
    ForeignKey,
    CheckConstraint
)
from app.db.database import Base


class WBCRecord(Base):
    __tablename__ = "wbc_records"

    __table_args__ = (
        CheckConstraint(
            "total_wbc_count >= 100 AND total_wbc_count <= 200000",
            name="check_wbc_count_range"
        ),
        CheckConstraint(
            "ref_range_min >= 0 AND ref_range_max > ref_range_min",
            name="check_wbc_ref_range"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    test_date = Column(Date, nullable=False, index=True)

    total_wbc_count = Column(Float, nullable=False)

    ref_range_min = Column(Float, nullable=False, default=4000.0)

    ref_range_max = Column(Float, nullable=False, default=11000.0)

    lab_name = Column(String(150), nullable=True)

    neutrophils_percent = Column(Float, nullable=True)

    lymphocytes_percent = Column(Float, nullable=True)

    monocytes_percent = Column(Float, nullable=True)

    eosinophils_percent = Column(Float, nullable=True)

    basophils_percent = Column(Float, nullable=True)

    notes = Column(String(500), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
