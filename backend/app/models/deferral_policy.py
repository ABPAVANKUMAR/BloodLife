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


class DeferralPolicy(Base):
    __tablename__ = "deferral_policies"

    __table_args__ = (
        CheckConstraint(
            "deferral_days >= 0 AND deferral_days <= 365",
            name="check_deferral_days"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    deferral_days = Column(Integer, nullable=False, default=90)
    description = Column(
        String(255),
        nullable=False,
        default="Standard clinical post-donation whole blood deferral period"
    )

    updated_by_user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )
