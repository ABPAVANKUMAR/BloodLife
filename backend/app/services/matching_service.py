
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.donor_profile import DonorProfile
from app.models.blood_request import BloodRequest
from app.services.location_service import calculate_distance_km, get_city_aliases


RBC_COMPATIBILITY = {
    "A+": ["A+", "A-", "O+", "O-"],
    "A-": ["A-", "O-"],
    "B+": ["B+", "B-", "O+", "O-"],
    "B-": ["B-", "O-"],
    "AB+": ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"],
    "AB-": ["A-", "B-", "AB-", "O-"],
    "O+": ["O+", "O-"],
    "O-": ["O-"]
}


def find_compatible_donors(
    db: Session,
    blood_request: BloodRequest,
    radius_km: int = 10
) -> list[dict]:

    if radius_km not in (5, 10, 25, 50):
        raise ValueError("Radius must be 5, 10, 25 or 50 km")

    compatible_groups = RBC_COMPATIBILITY.get(
        blood_request.blood_group
    )

    if not compatible_groups:
        return []

    city_aliases = get_city_aliases(blood_request.city or "")
    city_filters = [DonorProfile.city.ilike(f"%{alias}%") for alias in city_aliases] if city_aliases else [DonorProfile.city.ilike(blood_request.city)]

    donors = (
        db.query(DonorProfile)
        .filter(
            DonorProfile.user_id != blood_request.requester_id,
            or_(*city_filters),
            DonorProfile.blood_group.in_(compatible_groups),
            DonorProfile.is_available.is_(True),
            DonorProfile.discovery_consent.is_(True)
        )
        .all()
    )

    matches = []

    for donor in donors:

        # Calculate distance only when both locations are available.
        if (
            blood_request.latitude is not None
            and blood_request.longitude is not None
            and donor.latitude is not None
            and donor.longitude is not None
        ):
            distance = calculate_distance_km(
                blood_request.latitude,
                blood_request.longitude,
                donor.latitude,
                donor.longitude
            )

            if distance > radius_km:
                continue

        else:
            # City-level match only. Distance is unknown.
            distance = None

        matches.append({
            "donor_id": donor.id,
            "blood_group": donor.blood_group,
            "city": donor.city,
            "locality": donor.locality,
            "distance_km": distance
        })

    matches.sort(
        key=lambda donor: (
            donor["distance_km"] is None,
            donor["distance_km"] if donor["distance_km"] is not None else 0
        )
    )

    return matches
