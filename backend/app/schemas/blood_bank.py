from typing import Optional
from pydantic import BaseModel, ConfigDict


class BloodBankResponse(BaseModel):
    id: str
    name: str
    address: str
    city: str
    phone: Optional[str] = None
    latitude: float
    longitude: float
    distance_km: float
    source: str
    is_verified: bool
    opening_hours: Optional[str] = None
    website: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
