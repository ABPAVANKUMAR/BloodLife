
from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.models.user import User
from app.models.donor_profile import DonorProfile
from app.models.blood_request import BloodRequest


def create_blood_match_notification(
    db: Session,
    donor_id: int,
    blood_request: BloodRequest
) -> bool:

    donor = db.query(DonorProfile).filter(
        DonorProfile.id == donor_id
    ).first()

    if donor is None:
        return False

    user = db.query(User).filter(
        User.id == donor.user_id,
        User.is_active.is_(True)
    ).first()

    if user is None:
        return False
    if not user.notification_match_updates:
        return False

    # Check pending in session to prevent duplicate addition
    for obj in db.new:
        if (
            isinstance(obj, Notification)
            and getattr(obj, "request_id", None) == blood_request.id
            and getattr(obj, "recipient_user_id", None) == user.id
            and getattr(obj, "notification_type", None) == "blood_request_match"
        ):
            return False

    existing = db.query(Notification).filter(
        Notification.request_id == blood_request.id,
        Notification.recipient_user_id == user.id,
        Notification.notification_type == "blood_request_match"
    ).first()

    if existing:
        return False

    notification = Notification(
        recipient_user_id=user.id,
        request_id=blood_request.id,
        notification_type="blood_request_match",
        title="Emergency Blood Request",
        message=(
            f"A blood request needs {blood_request.blood_group} blood. "
            f"Hospital: {blood_request.hospital_name}. "
            f"City: {blood_request.city}. "
            "Please review the request and confirm your availability."
        ),
        is_read=False
    )

    db.add(notification)
    return True


def create_requester_match_notification(
    db: Session,
    blood_request: BloodRequest,
    match_count: int
) -> bool:

    if match_count <= 0:
        return False

    requester = db.query(User).filter(
        User.id == blood_request.requester_id,
        User.is_active.is_(True)
    ).first()

    if requester is None:
        return False
    if not requester.notification_match_updates:
        return False

    existing = db.query(Notification).filter(
        Notification.request_id == blood_request.id,
        Notification.recipient_user_id == requester.id,
        Notification.notification_type == "donor_match_found"
    ).first()

    message = (
        f"BloodLife found {match_count} compatible donor profile(s) "
        f"for your {blood_request.blood_group} blood request "
        f"at {blood_request.hospital_name}, {blood_request.city}. "
        "Please wait for donor confirmation."
    )

    if existing:
        existing.message = message
        return False

    notification = Notification(
        recipient_user_id=requester.id,
        request_id=blood_request.id,
        notification_type="donor_match_found",
        title="Compatible Donor Found",
        message=message,
        is_read=False
    )

    db.add(notification)
    return True
