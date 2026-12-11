
from typing import Literal
from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator
import re


# User registration
class UserRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    # Admin registration is intentionally not allowed
    role: Literal["donor", "requester"] = "requester"
    phone: str | None = Field(default=None, max_length=20)
    date_of_birth: date | None = None
    gender: str | None = Field(default=None, max_length=30)
    state: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    pin_code: str | None = Field(default=None, max_length=20)
    terms_accepted: bool = False
    terms_version: str = Field(default="1.0", max_length=30)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip()
        if not re.fullmatch(r"\+?[0-9][0-9\s-]{7,18}[0-9]", normalized):
            raise ValueError("Enter a valid mobile number.")
        return normalized

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


# User login
class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


# Safe user information returned by the API
class UserResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool
    is_verified: bool = False
    email_verification_status: str = "PENDING_VERIFICATION"
    email_verified_at: datetime | None = None
    risk_score: int = 0
    risk_level: str = "LOW_RISK"
    review_status: str = "NOT_REQUIRED"
    account_approval_status: str = "PENDING"
    email_admin_approved: bool = False
    registration_reference: str | None = None
    created_at: datetime | None = None
    profile_completion_status: str = "INCOMPLETE"
    account_information_request: str | None = None
    notification_account_updates: bool = True
    notification_request_updates: bool = True
    notification_match_updates: bool = True

    model_config = ConfigDict(from_attributes=True)


class RegisterResponse(UserResponse):
    verification_message: str
    registration_reference: str
    created_at: datetime


# Authentication response
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class InformationSubmissionRequest(BaseModel):
    information: str = Field(min_length=3, max_length=2000)
    registration_reference: str | None = Field(default=None, max_length=40)

    @field_validator("information")
    @classmethod
    def normalize_information(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 3:
            raise ValueError("Please provide at least 3 non-whitespace characters.")
        return normalized


class AccountDeleteRequest(BaseModel):
    confirm_phrase: str = Field(min_length=6, max_length=6)


class MessageResponse(BaseModel):
    message: str
    success: bool = True

