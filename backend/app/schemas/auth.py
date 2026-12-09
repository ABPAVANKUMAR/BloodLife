
from typing import Literal
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator


# User registration
class UserRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    # Admin registration is intentionally not allowed
    role: Literal["donor", "requester"] = "requester"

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

    model_config = ConfigDict(from_attributes=True)


class RegisterResponse(UserResponse):
    verification_message: str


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


class AccountDeleteRequest(BaseModel):
    confirm_phrase: str = Field(min_length=6, max_length=6)


class MessageResponse(BaseModel):
    message: str
    success: bool = True

