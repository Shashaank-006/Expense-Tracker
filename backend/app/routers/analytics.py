from typing import Optional

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_verified_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.analytics import AnalyticsSummaryResponse
from app.services.analytics_service import get_analytics_summary

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get(
    "/summary",
    response_model=AnalyticsSummaryResponse,
    summary="Financial summary, category breakdowns, cashflow trend, budgets, and recent activity",
)
def analytics_summary(
    request: Request,
    month: Optional[str] = Query(default=None),
    filter_by_month: bool = Query(default=True),
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    return get_analytics_summary(
        db,
        current_user.id,
        month=month,
        filter_by_month=filter_by_month,
        base_url=str(request.base_url).rstrip("/"),
    )
