from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AbuseReportCreate(BaseModel):
    category: Literal["account", "request", "donor_contact", "fraud", "other"]
    description: str = Field(min_length=10, max_length=2000)
    reported_user_id: int | None = None
    request_id: int | None = None

    @field_validator("description")
    @classmethod
    def description_must_be_meaningful(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 10:
            raise ValueError("Please describe the concern in at least 10 characters.")
        return normalized


class AbuseReportResolution(BaseModel):
    action: Literal["resolve", "dismiss"]
    resolution: str = Field(min_length=3, max_length=2000)


class AbuseReportResponse(BaseModel):
    id: int
    reporter_user_id: int
    reported_user_id: int | None = None
    request_id: int | None = None
    category: str
    description: str
    status: str
    resolution: str | None = None
    reviewed_by_user_id: int | None = None
    reviewed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
