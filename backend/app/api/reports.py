from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_verified_user
from app.db.database import get_db
from app.models.abuse_report import AbuseReport
from app.models.account_audit_log import AccountAuditLog
from app.models.blood_request import BloodRequest
from app.models.donation_participation import DonationParticipation
from app.models.user import User
from app.schemas.report import AbuseReportCreate, AbuseReportResolution, AbuseReportResponse


router = APIRouter(prefix="/api/reports", tags=["Trust and Safety"])


def require_admin(user: User) -> None:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin privileges required.")


@router.post("", response_model=AbuseReportResponse, status_code=status.HTTP_201_CREATED)
def create_abuse_report(
    data: AbuseReportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user),
):
    if data.reported_user_id:
        reported = db.query(User).filter(User.id == data.reported_user_id).first()
        if not reported:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reported account was not found.")
        if reported.id == current_user.id:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="You cannot report your own account.")

    if data.request_id:
        blood_request = db.query(BloodRequest).filter(BloodRequest.id == data.request_id).first()
        if not blood_request:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reported request was not found.")
        if blood_request.requester_id != current_user.id:
            donor_participating = db.query(DonationParticipation).filter(
                DonationParticipation.request_id == blood_request.id,
                DonationParticipation.donor_user_id == current_user.id,
            ).first()
            if not donor_participating:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You cannot report an unrelated request.")

    report = AbuseReport(
        reporter_user_id=current_user.id,
        reported_user_id=data.reported_user_id,
        request_id=data.request_id,
        category=data.category,
        description=data.description.strip(),
        status="OPEN",
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.get("/mine", response_model=list[AbuseReportResponse])
def get_my_reports(db: Session = Depends(get_db), current_user: User = Depends(get_verified_user)):
    return (
        db.query(AbuseReport)
        .filter(AbuseReport.reporter_user_id == current_user.id)
        .order_by(AbuseReport.created_at.desc())
        .all()
    )


@router.get("", response_model=list[AbuseReportResponse])
def get_admin_reports(
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user),
):
    require_admin(current_user)
    query = db.query(AbuseReport)
    if status_filter:
        normalized = status_filter.upper()
        if normalized not in {"OPEN", "UNDER_REVIEW", "RESOLVED", "DISMISSED"}:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid report status.")
        query = query.filter(AbuseReport.status == normalized)
    return query.order_by(AbuseReport.created_at.desc()).all()


@router.patch("/{report_id}/resolve", response_model=AbuseReportResponse)
def resolve_admin_report(
    report_id: int,
    data: AbuseReportResolution,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user),
):
    require_admin(current_user)
    report = db.query(AbuseReport).filter(AbuseReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    now = datetime.now(timezone.utc)
    report.status = "RESOLVED" if data.action == "resolve" else "DISMISSED"
    report.resolution = data.resolution.strip()
    report.reviewed_by_user_id = current_user.id
    report.reviewed_at = now
    db.add(AccountAuditLog(
        actor_user_id=current_user.id,
        target_user_id=report.reported_user_id or report.reporter_user_id,
        action=f"ABUSE_REPORT_{report.status}",
        reason=data.resolution.strip(),
        created_at=now,
    ))
    db.commit()
    db.refresh(report)
    return report
