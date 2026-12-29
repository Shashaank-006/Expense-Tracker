from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import normalize_email


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    is_verified: bool
    verified_at: Optional[datetime] = None
    currency: str
    currency_symbol: str
    date_joined: datetime


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    email: Optional[EmailStr] = None
    currency: Optional[str] = Field(default=None, min_length=1, max_length=10)
    currency_symbol: Optional[str] = Field(default=None, min_length=1, max_length=8)

    @field_validator("full_name")
    @classmethod
    def trim_name(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if v is not None else v

    @field_validator("email")
    @classmethod
    def normalize(cls, v: Optional[EmailStr]) -> Optional[str]:
        return normalize_email(str(v)) if v is not None else None
