from typing import Optional

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_verified_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.transaction import PaginatedTransactionsResponse
from app.services.transaction_service import query_transactions

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.get(
    "",
    response_model=PaginatedTransactionsResponse,
    summary="Unified paginated/filtered transactions with optional CSV export",
)
def get_transactions(
    request: Request,
    type: str = Query(default="all"),
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    month: Optional[str] = Query(default=None),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    min_amount: Optional[str] = Query(default=None),
    max_amount: Optional[str] = Query(default=None),
    sort_by: str = Query(default="date-desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    export: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    base_url = str(request.base_url).rstrip("/")
    is_csv = (export or "").strip().lower() == "csv"

    result = query_transactions(
        db,
        current_user.id,
        txn_type=type,
        search=search,
        category=category,
        month=month,
        start_date=start_date,
        end_date=end_date,
        min_amount=min_amount,
        max_amount=max_amount,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
        export_csv=is_csv,
        base_url=base_url,
    )

    if is_csv:
        csv_content, filename = result
        return Response(
            content=csv_content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    return result
