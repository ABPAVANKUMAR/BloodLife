from fastapi import APIRouter, Depends, Query, HTTPException, status
from typing import List, Optional

from app.schemas.blood_bank import BloodBankResponse
from app.services.blood_bank_service import get_nearby_blood_banks
from app.services.location_service import geocode_location
from app.models.user import User
from app.core.dependencies import get_current_user


router = APIRouter(
    prefix="/api/blood-banks",
    tags=["Nearby Blood Banks"]
)


@router.get(
    "/nearby",
    response_model=List[BloodBankResponse]
)
def find_nearby_blood_banks(
    latitude: Optional[float] = Query(default=None, ge=-90, le=90),
    longitude: Optional[float] = Query(default=None, ge=-180, le=180),
    radius_km: int = Query(default=25, ge=1, le=150),
    city: Optional[str] = Query(default=None, max_length=100),
    current_user: User = Depends(get_current_user)
):
    """
    Discover verified blood banks near the user using OpenStreetMap and official registries.
    Never returns synthetic or fake blood bank contacts or availability.
    """
    search_lat = latitude
    search_lon = longitude

    if (search_lat is None or search_lon is None) and city:
        coords = geocode_location(city)
        if coords:
            search_lat, search_lon = coords

    if search_lat is None or search_lon is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please provide latitude/longitude or a valid city name"
        )

    results = get_nearby_blood_banks(
        latitude=search_lat,
        longitude=search_lon,
        radius_km=float(radius_km)
    )

    return results
