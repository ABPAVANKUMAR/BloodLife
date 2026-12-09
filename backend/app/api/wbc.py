from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.models.wbc_record import WBCRecord
from app.schemas.wbc import WBCRecordCreate, WBCRecordResponse
from app.core.dependencies import get_verified_user


router = APIRouter(
    prefix="/api/wbc",
    tags=["WBC Health Records"]
)


@router.get(
    "/records",
    response_model=list[WBCRecordResponse]
)
def get_my_wbc_records(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Retrieve all verified laboratory WBC results entered by the authenticated user.
    """
    records = (
        db.query(WBCRecord)
        .filter(WBCRecord.user_id == current_user.id)
        .order_by(WBCRecord.test_date.desc(), WBCRecord.id.desc())
        .all()
    )
    return records


@router.post(
    "/records",
    response_model=WBCRecordResponse,
    status_code=status.HTTP_201_CREATED
)
def create_wbc_record(
    record_data: WBCRecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Store an actual user-entered WBC laboratory test result.
    """
    new_record = WBCRecord(
        user_id=current_user.id,
        **record_data.model_dump()
    )

    try:
        db.add(new_record)
        db.commit()
        db.refresh(new_record)
    except Exception:
        db.rollback()
        raise

    return new_record


@router.delete(
    "/records/{record_id}",
    status_code=status.HTTP_200_OK
)
def delete_wbc_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_verified_user)
):
    """
    Delete a specific WBC laboratory record belonging to the authenticated user.
    """
    record = (
        db.query(WBCRecord)
        .filter(
            WBCRecord.id == record_id,
            WBCRecord.user_id == current_user.id
        )
        .first()
    )

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="WBC record not found"
        )

    try:
        db.delete(record)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {"message": "Record deleted successfully", "id": record_id}
