from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.db.database import get_db
from app.models.donor_profile import DonorProfile
from app.models.blood_request import BloodRequest
from app.models.donation_record import DonationRecord
from app.models.certificate import Certificate
from app.services.ai_matching_service import generate_ai_match_triage
from app.schemas.blood_request import BloodGroup

router = APIRouter(
    prefix="/api/analytics",
    tags=["Analytics"]
)

@router.get("/platform-summary")
def get_platform_summary(db: Session = Depends(get_db)):
    """
    Returns platform-wide non-sensitive statistical metrics for community transparency and analytics.
    """
    total_donors = db.query(DonorProfile).count()
    available_donors = db.query(DonorProfile).filter(DonorProfile.is_available.is_(True)).count()
    consenting_donors = db.query(DonorProfile).filter(DonorProfile.discovery_consent.is_(True)).count()

    total_requests = db.query(BloodRequest).count()
    fulfilled_requests = db.query(BloodRequest).filter(BloodRequest.status == "fulfilled").count()

    units_req_sum = db.query(func.sum(BloodRequest.units_required)).scalar() or 0
    units_ful_sum = db.query(func.sum(BloodRequest.units_fulfilled)).scalar() or 0

    total_records = db.query(DonationRecord).count()
    total_certificates = db.query(Certificate).count()

    # Blood group distribution
    groups = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
    blood_group_counts = {}
    for g in groups:
        count = db.query(DonorProfile).filter(DonorProfile.blood_group == g).count()
        blood_group_counts[g] = count

    # Distinct cities served
    donor_cities = [c[0] for c in db.query(DonorProfile.city).distinct().all() if c[0]]
    request_cities = [c[0] for c in db.query(BloodRequest.city).distinct().all() if c[0]]
    all_cities = sorted(list(set(donor_cities + request_cities)))

    return {
        "donors": {
            "total_registered": total_donors,
            "currently_available": available_donors,
            "discovery_consenting": consenting_donors,
            "distribution_by_group": blood_group_counts
        },
        "requests": {
            "total_broadcast": total_requests,
            "fully_fulfilled": fulfilled_requests,
            "units_requested": units_req_sum,
            "units_fulfilled": units_ful_sum,
            "fulfillment_rate_percent": round((units_ful_sum / units_req_sum * 100), 1) if units_req_sum > 0 else 0
        },
        "impact": {
            "total_verified_donations": total_records,
            "e_certificates_issued": total_certificates,
            "cities_covered": len(all_cities),
            "top_active_cities": all_cities[:6]
        }
    }
