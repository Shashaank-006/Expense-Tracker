from typing import List, Optional
from pydantic import BaseModel

from app.schemas.transaction import TransactionItem


class AnalyticsSummaryBlock(BaseModel):
    total_income: float
    total_expense: float
    total_balance: float
    savings_rate: float
    month_income: float
    month_expense: float
    month_balance: float
    selected_month: str
    total_transactions_count: int


class CategoryExpenseItem(BaseModel):
    category: str
    total: float
    count: int
    percentage: float


class CategoryIncomeItem(BaseModel):
    category: str
    total: float
    count: int


class MonthlyCashflowItem(BaseModel):
    month: str
    income: float
    expense: float
    net: float


class OverallBudgetSummary(BaseModel):
    id: int
    amount: float
    spent: float
    remaining: float
    percentage: float


class CategoryBudgetSummary(BaseModel):
    id: int
    category: str
    amount: float
    spent: float
    remaining: float
    percentage: float


class BudgetOverviewBlock(BaseModel):
    overall: Optional[OverallBudgetSummary] = None
    categories: List[CategoryBudgetSummary]


class AnalyticsSummaryResponse(BaseModel):
    summary: AnalyticsSummaryBlock
    category_expenses: List[CategoryExpenseItem]
    category_incomes: List[CategoryIncomeItem]
    monthly_cashflow: List[MonthlyCashflowItem]
    budget_overview: BudgetOverviewBlock
    recent_transactions: List[TransactionItem]
