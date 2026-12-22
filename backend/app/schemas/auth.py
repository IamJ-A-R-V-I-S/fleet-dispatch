from datetime import UTC, datetime
from uuid import UUID

from app.models.enums import UserRole
from pydantic import BaseModel, ConfigDict, Field, field_validator


def _normalize_phone(value: str) -> str:
    cleaned = value.strip().replace(" ", "").replace("-", "")
    if not cleaned:
        raise ValueError("Phone number is required")
    digits = cleaned.removeprefix("+")
    if not digits.isdigit() or not (10 <= len(digits) <= 15):
        raise ValueError("Phone number must contain 10 to 15 digits")
    return f"+{digits}" if cleaned.startswith("+") else digits


class OtpRequestIn(BaseModel):
    phone: str

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return _normalize_phone(value)


class OtpRequestOut(BaseModel):
    status: str = "sent"
    expires_in_seconds: int
    debug_code: str | None = None


class OtpVerifyIn(BaseModel):
    phone: str
    code: str = Field(min_length=4, max_length=8)
    role: UserRole = UserRole.SHIPPER
    full_name: str = Field(default="", max_length=120)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return _normalize_phone(value)

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped.isdigit():
            raise ValueError("OTP code must contain digits only")
        return stripped


class TokenPairOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: UUID
    role: UserRole


class RefreshIn(BaseModel):
    refresh_token: str = Field(min_length=10)


class PasswordSignupIn(BaseModel):
    phone: str
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.SHIPPER
    full_name: str = Field(default="", max_length=120)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return _normalize_phone(value)


class PasswordLoginIn(BaseModel):
    phone: str
    password: str = Field(min_length=1, max_length=128)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return _normalize_phone(value)


class FcmTokenIn(BaseModel):
    fcm_token: str = Field(min_length=10, max_length=255)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    phone: str
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None


def utcnow() -> datetime:
    return datetime.now(UTC)
