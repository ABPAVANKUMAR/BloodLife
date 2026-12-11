
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.security import decode_access_token, is_token_revoked
from app.db.database import get_db
from app.models.user import User


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if is_token_revoked(credentials.credentials):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = payload.get("sub")

        if not user_id or not user_id.isdigit():
            raise ValueError("Invalid user ID")

    except (JWTError, ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    user = db.query(User).filter(
        User.id == int(user_id)
    ).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    approval_status = getattr(user, "account_approval_status", None)
    if not approval_status:
        approval_status = "APPROVED" if user.role == "admin" else "PENDING"
    if user.role != "admin" and approval_status != "APPROVED":
        detail = "Your account is awaiting administrator approval."
        if approval_status == "REJECTED":
            detail = "Your account registration was rejected."
        elif approval_status == "SUSPENDED":
            detail = "Your account has been suspended."
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Your account is inactive.")

    return user


def get_verified_user(user: User = Depends(get_current_user)):
    if user.role != "admin" and getattr(user, "account_approval_status", "PENDING") != "APPROVED":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account must be approved by an administrator before using BloodLife workflows.",
        )
    return user
