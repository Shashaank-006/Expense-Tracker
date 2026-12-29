from datetime import datetime
from decimal import Decimal
import re
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class BudgetCreate(BaseModel):
    category: Optional[str] = Field(default=None, max_length=50)
    amount: Decimal
    month: Optional[str] = Field(default=None, max_length=7)

    @field_validator("amount")
    @classmethod
    def positive_amount(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Budget limit must be greater than zero.")
        return v

    @field_validator("category")
    @classmethod
    def empty_to_none(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned if cleaned else None

    @field_validator("month")
    @classmethod
    def validate_month(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not MONTH_RE.match(v):
            raise ValueError("Month must be in YYYY-MM format.")
        return v


class BudgetUpdate(BaseModel):
    category: Optional[str] = Field(default=None, max_length=50)
    amount: Optional[Decimal] = None
    month: Optional[str] = Field(default=None, max_length=7)

    @field_validator("amount")
    @classmethod
    def positive_amount(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        if v is not None and v <= 0:
            raise ValueError("Budget limit must be greater than zero.")
        return v

    @field_validator("month")
    @classmethod
    def validate_month(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not MONTH_RE.match(v):
            raise ValueError("Month must be in YYYY-MM format.")
        return v


class BudgetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    category: Optional[str] = None
    amount: float
    month: str
    created_at: datetime
    updated_at: datetime
