from __future__ import annotations

import secrets
import sys
from pathlib import Path
from urllib.parse import urlparse

import httpx
from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import and_, func, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.config import settings
from app.core.security import hash_password
from app.db.database import SessionLocal, engine
from app.models.user import User


ADMIN_LOCK_ID = 1279415365
ADMIN_REVIEW_PATH = "/api/admin/accounts/review-summary"


def fail(message: str) -> int:
    print(message, file=sys.stderr)
    return 1


def get_admins(db) -> list:
    password_configured = and_(
        User.hashed_password.isnot(None),
        User.hashed_password != "",
    ).label("password_configured")
    return (
        db.query(User.id, User.email, User.is_active, password_configured)
        .filter(User.role == "admin")
        .order_by(User.id)
        .all()
    )


def report_existing_admins(admins: list) -> None:
    print("An admin account already exists. No changes were made.")
    for admin in admins:
        print(
            f"Admin email: {admin.email}; active: {bool(admin.is_active)}; "
            f"password configured: {bool(admin.password_configured)}"
        )


def validate_api_origin(raw_origin: str) -> str:
    origin = raw_origin.strip().rstrip("/")
    parsed = urlparse(origin)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Enter the HTTPS production API origin only, e.g. https://api.example.org.")
    return origin


def verify_production_access(api_origin: str, email: str, password: str) -> bool:
    try:
        with httpx.Client(timeout=15.0, follow_redirects=False) as client:
            health = client.get(f"{api_origin}/api/health")
            health_data = health.json() if health.status_code == 200 else {}
            if not (
                health.status_code == 200
                and health_data.get("environment", "").lower() == "production"
                and health_data.get("database") == "connected"
                and health_data.get("dialect") == "postgresql"
            ):
                print("Production API preflight failed; account login was not tested.")
                return False

            login = client.post(
                f"{api_origin}/api/auth/login",
                json={"email": email, "password": password},
            )
            if login.status_code != 200:
                print(f"Production login verification failed (HTTP {login.status_code}).")
                return False

            response_data = login.json()
            user = response_data.get("user") or {}
            token = response_data.get("access_token")
            if (
                user.get("role") != "admin"
                or user.get("email", "").lower() != email
                or not user.get("is_active")
                or not token
            ):
                print("Production login returned an unexpected account; admin access was not verified.")
                return False

            access = client.get(
                f"{api_origin}{ADMIN_REVIEW_PATH}",
                headers={"Authorization": f"Bearer {token}"},
            )
            if access.status_code != 200:
                print(f"Protected admin endpoint verification failed (HTTP {access.status_code}).")
                return False
            return True
    except (httpx.HTTPError, ValueError):
        print("Production API verification could not complete.")
        return False


def main() -> int:
    backend_env = Path(__file__).resolve().parents[1] / ".env"
    if not backend_env.is_file():
        return fail("Provisioning stopped: backend/.env is missing. No database changes were made.")
    if not settings.DATABASE_URL or engine is None or SessionLocal is None:
        return fail("Provisioning stopped: DATABASE_URL is not configured. No database changes were made.")

    try:
        database_url = make_url(settings.DATABASE_URL)
    except Exception:
        return fail("Provisioning stopped: DATABASE_URL is invalid. No database changes were made.")

    if (
        database_url.get_backend_name() != "postgresql"
        or not database_url.host
        or not database_url.host.lower().endswith(".neon.tech")
    ):
        return fail("Provisioning stopped: DATABASE_URL must point to Neon PostgreSQL. No changes were made.")

    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
            admins = get_admins(db)
    except SQLAlchemyError:
        return fail("Provisioning stopped: Neon could not be queried. No changes were made.")

    if admins:
        report_existing_admins(admins)
        return 0

    try:
        email = str(TypeAdapter(EmailStr).validate_python(input("Intended admin email: ").strip())).lower()
    except (ValidationError, ValueError):
        return fail("Provisioning stopped: enter a valid admin email. No changes were made.")

    with SessionLocal() as db:
        email_in_use = (
            db.query(User.id)
            .filter(func.lower(User.email) == email)
            .first()
        )
    if email_in_use:
        return fail("Provisioning stopped: that email is already assigned to an account. No changes were made.")

    full_name = input("Admin display name: ").strip()
    if len(full_name) < 2 or len(full_name) > 120:
        return fail("Provisioning stopped: display name must be 2-120 characters. No changes were made.")

    confirmation = input("Confirm you control this email inbox by typing YES: ").strip()
    if confirmation != "YES":
        return fail("Provisioning cancelled. No database changes were made.")

    try:
        api_origin = validate_api_origin(input("Production API origin (HTTPS): "))
    except ValueError as exc:
        return fail(f"Provisioning stopped: {exc} No database changes were made.")

    password = secrets.token_urlsafe(32)
    try:
        with SessionLocal() as db:
            # Serialize provisioning attempts so concurrent runs cannot both create an admin.
            db.execute(text("SELECT pg_advisory_xact_lock(:lock_id)"), {"lock_id": ADMIN_LOCK_ID})
            admins = get_admins(db)
            if admins:
                db.rollback()
                report_existing_admins(admins)
                return 0

            email_in_use = (
                db.query(User.id)
                .filter(func.lower(User.email) == email)
                .first()
            )
            if email_in_use:
                db.rollback()
                return fail("Provisioning stopped: that email is already assigned to an account. No changes were made.")

            admin = User(
                full_name=full_name,
                email=email,
                hashed_password=hash_password(password),
                role="admin",
                is_active=True,
                is_verified=False,
                email_verification_status="PENDING_VERIFICATION",
            )
            db.add(admin)
            db.commit()
    except (IntegrityError, SQLAlchemyError):
        return fail("Admin creation failed; the transaction was rolled back. No existing records were changed.")

    verified = verify_production_access(api_origin, email, password)
    if verified:
        print("Verified: production login succeeded and the protected admin review endpoint returned HTTP 200.")
    else:
        print("NOT VERIFIED: the admin row was created, but production login/admin access did not verify.")
    print(f"Admin email: {email}")
    print(f"Temporary password: {password}")
    print("This password was generated for this run and is not stored in the script.")
    return 0 if verified else 2


if __name__ == "__main__":
    raise SystemExit(main())
