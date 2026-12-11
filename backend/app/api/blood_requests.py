
from datetime import datetime, timedelta, timezone
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status
)
from sqlalchemy.orm import Session

from app.db.database import get_db

from app.models.blood_request import BloodRequest
from app.models.user import User
from app.models.donor_match import DonorMatch
from app.models.donation_participation import DonationParticipation

from app.schemas.blood_request import (
    BloodRequestCreate,
    BloodRequestResponse,
    BloodRequestStatusUpdate,
    DonorMatchResponse
)

from app.core.dependencies import get_verified_user

from app.services.location_service import geocode_location
from app.services.matching_service import (
    find_compatible_donors
)

from app.services.notification_service import (
    create_requester_match_notification
)
from app.services.lifecycle_service import (
    create_participations_for_request
)


router = APIRouter(
    prefix="/api/requests",
    tags=["Emergency Blood Requests"]
)


# --------------------------------------------------
# FIND DONORS AND CREATE NOTIFICATIONS
# --------------------------------------------------

def expire_request_if_needed(db: Session, blood_request: BloodRequest) -> bool:
    expires_at = blood_request.expires_at
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if (
        blood_request.status in ("open", "matched")
        and expires_at is not None
        and expires_at <= datetime.now(timezone.utc)
    ):
        blood_request.status = "cancelled"
        blood_request.cancellation_reason = "Request expired automatically"
        blood_request.updated_at = datetime.now(timezone.utc)
        db.query(DonationParticipation).filter(
            DonationParticipation.request_id == blood_request.id,
            DonationParticipation.status == "PENDING",
        ).update({
            DonationParticipation.status: "CANCELLED",
            DonationParticipation.cancelled_at: datetime.now(timezone.utc),
        })
        return True
    return False


def process_request_matches(
    db: Session,
    blood_request: BloodRequest,
    radius_km: int = 25
):
    matches = find_compatible_donors(
        db=db,
        blood_request=blood_request,
        radius_km=radius_km
    )

    # Ensure eligible non-deferred donors receive participations & match notifications
    create_participations_for_request(
        db=db,
        blood_request=blood_request,
        radius_km=radius_km
    )

    for match in matches:
        donor_id = match["donor_id"]
        distance = match["distance_km"]

        # Save a donor match only when distance is known.
        if distance is not None:

            existing_match = db.query(DonorMatch).filter(
                DonorMatch.request_id == blood_request.id,
                DonorMatch.donor_id == donor_id
            ).first()

            if existing_match:
                existing_match.distance_km = distance

            else:
                db.add(
                    DonorMatch(
                        request_id=blood_request.id,
                        donor_id=donor_id,
                        distance_km=distance,
                        status="pending"
                    )
                )

    # Notify requester when compatible profiles are found.
    create_requester_match_notification(
        db=db,
        blood_request=blood_request,
        match_count=len(matches)
    )

    return matches


# --------------------------------------------------
# CREATE EMERGENCY BLOOD REQUEST
# --------------------------------------------------

@router.post(
    "",
    response_model=BloodRequestResponse,
    status_code=status.HTTP_201_CREATED
)
def create_blood_request(
    request_data: BloodRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):

    if current_user.role != "requester":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only requester accounts can create blood requests"
        )

    if (
        (request_data.latitude is None)
        != (request_data.longitude is None)
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Latitude and longitude must both be provided or both be omitted"
        )

    duplicate = (
        db.query(BloodRequest)
        .filter(
            BloodRequest.requester_id == current_user.id,
            BloodRequest.status.in_(["open", "matched"]),
            BloodRequest.blood_group == request_data.blood_group,
            BloodRequest.component_type == request_data.component_type,
            BloodRequest.hospital_name.ilike(request_data.hospital_name.strip()),
            BloodRequest.city.ilike(request_data.city.strip()),
        )
        .first()
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A similar active blood request already exists (request #{duplicate.id}).",
        )

    req_payload = request_data.model_dump()
    if req_payload.get("latitude") is None and req_payload.get("longitude") is None:
        coords = geocode_location(req_payload.get("city"), req_payload.get("locality"))
        if coords:
            req_payload["latitude"] = coords[0]
            req_payload["longitude"] = coords[1]

    expires_at = datetime.now(timezone.utc) + (timedelta(days=7) if req_payload.get("request_classification") == "SCHEDULED" else timedelta(hours=72))
    new_request = BloodRequest(
        requester_id=current_user.id,
        expires_at=expires_at,
        **req_payload
    )

    try:
        db.add(new_request)
        db.flush()
        db.refresh(new_request)

        # Record donor matches, participations, and notifications consistently
        if new_request.component_type == "RED_BLOOD_CELLS":
            process_request_matches(db=db, blood_request=new_request, radius_km=25)

        db.commit()
        db.refresh(new_request)

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error)
        )

    except Exception:
        db.rollback()
        raise

    return new_request


# --------------------------------------------------
# GET MY BLOOD REQUESTS
# --------------------------------------------------

@router.get(
    "/my",
    response_model=list[BloodRequestResponse]
)
def get_my_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):

    requests = (
        db.query(BloodRequest)
        .filter(
            BloodRequest.requester_id == current_user.id
        )
        .order_by(BloodRequest.created_at.desc())
        .all()
    )

    return requests


# --------------------------------------------------
# GET ALL OPEN BLOOD REQUESTS
# --------------------------------------------------

@router.get(
    "",
    response_model=list[BloodRequestResponse]
)
def get_open_requests(
    city: str | None = Query(
        default=None,
        min_length=2,
        max_length=100
    ),
    blood_group: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):

    query = db.query(BloodRequest).filter(
        BloodRequest.status == "open"
    )

    if city:
        query = query.filter(
            BloodRequest.city.ilike(city)
        )

    if blood_group:
        valid_groups = (
            "A+", "A-", "B+", "B-",
            "AB+", "AB-", "O+", "O-"
        )

        if blood_group not in valid_groups:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid blood group"
            )

        query = query.filter(
            BloodRequest.blood_group == blood_group
        )

    rows = query.order_by(
        BloodRequest.created_at.desc()
    ).all()

    safe_results = []
    expired_any = False
    for req in rows:
        if expire_request_if_needed(db, req):
            expired_any = True
            continue
        item = BloodRequestResponse.model_validate(req)
        # Never expose requester contact phone publicly before donor acceptance
        if req.requester_id != current_user.id and current_user.role != "admin":
            item.contact_phone = None
        safe_results.append(item)
    if expired_any:
        db.commit()
    return safe_results


# --------------------------------------------------
# GET BLOOD REQUEST BY ID
# --------------------------------------------------

@router.get(
    "/{request_id}",
    response_model=BloodRequestResponse
)
def get_request_by_id(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):

    blood_request = db.query(BloodRequest).filter(
        BloodRequest.id == request_id
    ).first()

    if not blood_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Blood request not found"
        )

    if (
        blood_request.requester_id != current_user.id
        and current_user.role != "admin"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot view another user's request"
        )

    return blood_request


# --------------------------------------------------
# FIND AND SAVE COMPATIBLE DONORS
# --------------------------------------------------

@router.get(
    "/{request_id}/matches",
    response_model=list[DonorMatchResponse]
)
def get_request_matches(
    request_id: int,
    radius_km: int = Query(default=10),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):

    blood_request = db.query(BloodRequest).filter(
        BloodRequest.id == request_id
    ).first()

    if not blood_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Blood request not found"
        )

    if (
        blood_request.requester_id != current_user.id
        and current_user.role != "admin"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot view matches for another user's request"
        )

    if expire_request_if_needed(db, blood_request):
        db.commit()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This blood request has expired")

    if blood_request.status not in ("open", "matched"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Matching is unavailable for closed requests"
        )

    try:
        matches = process_request_matches(
            db=db,
            blood_request=blood_request,
            radius_km=radius_km
        )

        db.commit()

        return matches

    except ValueError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error)
        )

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# UPDATE BLOOD REQUEST STATUS
# --------------------------------------------------

@router.patch(
    "/{request_id}/status",
    response_model=BloodRequestResponse
)
def update_request_status(
    request_id: int,
    status_data: BloodRequestStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):

    blood_request = db.query(BloodRequest).filter(
        BloodRequest.id == request_id
    ).first()

    if not blood_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Blood request not found"
        )

    if (
        blood_request.requester_id != current_user.id
        and current_user.role != "admin"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot update another user's request"
        )

    if blood_request.status in ("fulfilled", "cancelled"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This request is already closed"
        )

    blood_request.status = status_data.status

    if status_data.status == "cancelled":
        blood_request.cancellation_reason = status_data.cancellation_reason.strip()
        now_utc = datetime.now(timezone.utc)
        db.query(DonationParticipation).filter(
            DonationParticipation.request_id == blood_request.id,
            DonationParticipation.status == "PENDING"
        ).update({
            DonationParticipation.status: "CANCELLED",
            DonationParticipation.cancelled_at: now_utc
        })

    try:
        db.commit()
        db.refresh(blood_request)

    except Exception:
        db.rollback()
        raise

    return blood_request
