from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator


class WBCRecordCreate(BaseModel):
    test_date: date
    total_wbc_count: float = Field(..., ge=100, le=200000, description="Total WBC count in cells/µL")
    ref_range_min: float = Field(default=4000.0, ge=0, description="Lab-specific reference range min")
    ref_range_max: float = Field(default=11000.0, ge=100, description="Lab-specific reference range max")
    lab_name: Optional[str] = Field(default=None, max_length=150)
    neutrophils_percent: Optional[float] = Field(default=None, ge=0, le=100)
    lymphocytes_percent: Optional[float] = Field(default=None, ge=0, le=100)
    monocytes_percent: Optional[float] = Field(default=None, ge=0, le=100)
    eosinophils_percent: Optional[float] = Field(default=None, ge=0, le=100)
    basophils_percent: Optional[float] = Field(default=None, ge=0, le=100)
    notes: Optional[str] = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_reference_range(self):
        if self.ref_range_max <= self.ref_range_min:
            raise ValueError("Reference range maximum must be greater than minimum")
        return self


class WBCRecordResponse(BaseModel):
    id: int
    user_id: int
    test_date: date
    total_wbc_count: float
    ref_range_min: float
    ref_range_max: float
    lab_name: Optional[str] = None
    neutrophils_percent: Optional[float] = None
    lymphocytes_percent: Optional[float] = None
    monocytes_percent: Optional[float] = None
    eosinophils_percent: Optional[float] = None
    basophils_percent: Optional[float] = None
    notes: Optional[str] = None
    created_at: datetime
    status: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="after")
    def compute_status(self):
        if self.total_wbc_count < self.ref_range_min:
            self.status = "Below reference range"
        elif self.total_wbc_count > self.ref_range_max:
            self.status = "Above reference range"
        else:
            self.status = "Within reference range"
        return self
