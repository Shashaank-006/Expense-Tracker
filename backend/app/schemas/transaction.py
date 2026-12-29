from typing import List, Optional
from pydantic import BaseModel


class TransactionItem(BaseModel):
    id: int
    type: str
    title: str
    amount: float
    category: str
    date: Optional[str] = None
    description: str = ""
    receipt: Optional[str] = None
    created_at: Optional[str] = None


class TransactionFilterSummary(BaseModel):
    filtered_income: float
    filtered_expense: float
    filtered_net: float
    total_count: int


class PaginatedTransactionsResponse(BaseModel):
    count: int
    total_pages: int
    current_page: int
    page_size: int
    has_next: bool
    has_previous: bool
    summary: TransactionFilterSummary
    results: List[TransactionItem]
