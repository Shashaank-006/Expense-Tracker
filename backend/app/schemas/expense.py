from datetime import date as date_type, datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


class ExpenseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    amount: float
    category: str
    date: date_type
    description: str
    receipt: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class PaginatedExpenseResponse(BaseModel):
    count: int
    total_pages: int
    current_page: int
    page_size: int
    has_next: bool
    has_previous: bool
    results: List[ExpenseResponse]


class ExpensePayload(BaseModel):
    title: str = Field(..., min_length=1, max_length=150)
    amount: Decimal
    category: str = Field(..., min_length=1, max_length=50)
    date: date_type
    description: str = ""

    @field_validator("amount")
    @classmethod
    def positive_amount(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Amount must be greater than zero.")
        return v
