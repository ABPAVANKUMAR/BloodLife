
from datetime import date, timedelta

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.donor_profile import DonorProfile
from app.models.blood_request import BloodRequest
from app.models.user import User
from app.models.deferral_policy import DeferralPolicy
from app.services.compatibility_service import (
    compatible_red_blood_cell_donor_groups,
    is_valid_blood_group,
)
from app.services.location_service import calculate_distance_km, get_city_aliases


RBC_COMPATIBILITY = {
    recipient: list(donors)
    for recipient, donors in {
        group: compatible_red_blood_cell_donor_groups(group)
        for group in ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")
    }.items()
}


def find_compatible_donors(
    db: Session,
    blood_request: BloodRequest,
    radius_km: int = 10
) -> list[dict]:

    if radius_km not in (5, 10, 25, 50):
        raise ValueError("Radius must be 5, 10, 25 or 50 km")

    if not is_valid_blood_group(blood_request.blood_group):
        raise ValueError("Invalid blood group")

    compatible_groups = compatible_red_blood_cell_donor_groups(blood_request.blood_group)

    city_aliases = get_city_aliases(blood_request.city or "")
    city_filters = [DonorProfile.city.ilike(f"%{alias}%") for alias in city_aliases] if city_aliases else [DonorProfile.city.ilike(blood_request.city)]

    donors = (
        db.query(DonorProfile)
        .join(User, User.id == DonorProfile.user_id)
        .filter(
            DonorProfile.user_id != blood_request.requester_id,
            or_(*city_filters),
            DonorProfile.blood_group.in_(tuple(compatible_groups)),
            DonorProfile.is_available.is_(True),
            DonorProfile.discovery_consent.is_(True),
            User.is_active.is_(True),
            User.account_approval_status == "APPROVED",
        )
        .all()
    )

    matches = []

    policy = db.query(DeferralPolicy).order_by(DeferralPolicy.id.desc()).first()
    deferral_days = policy.deferral_days if policy else 90

    for donor in donors:
        if donor.last_donation_date:
            next_eligible = donor.last_donation_date + timedelta(days=deferral_days)
            if next_eligible > date.today():
                continue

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
