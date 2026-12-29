from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_verified_user
from app.database.session import get_db
from app.models.budget import Budget
from app.models.user import User
from app.schemas.budget import BudgetCreate, BudgetResponse, BudgetUpdate

router = APIRouter(prefix="/budgets", tags=["Budgets"])


def _get_user_budget(db: Session, budget_id: int, user_id: int) -> Budget:
    budget = db.execute(
        select(Budget).where(Budget.id == budget_id, Budget.user_id == user_id)
    ).scalar_one_or_none()
    if budget is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget record not found.",
        )
    return budget


@router.get("", response_model=List[BudgetResponse], summary="List user budgets")
def list_budgets(
    month: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    stmt = select(Budget).where(Budget.user_id == current_user.id)
    if month:
        stmt = stmt.where(Budget.month == month.strip())
    stmt = stmt.order_by(Budget.month.desc(), Budget.category.asc())
    return db.execute(stmt).scalars().all()


@router.post("", response_model=BudgetResponse, summary="Create or upsert a monthly budget")
def create_or_update_budget(
    payload: BudgetCreate,
    response: Response,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    target_month = payload.month or datetime.now(timezone.utc).strftime("%Y-%m")
    cat_filter = (
        Budget.category.is_(None)
        if payload.category is None
        else Budget.category == payload.category
    )
    existing = db.execute(
        select(Budget).where(
            Budget.user_id == current_user.id,
            Budget.month == target_month,
            cat_filter,
        )
    ).scalar_one_or_none()

    if existing is not None:
        existing.amount = payload.amount
        db.commit()
        db.refresh(existing)
        response.status_code = status.HTTP_200_OK
        return existing

    budget = Budget(
        user_id=current_user.id,
        category=payload.category,
        amount=payload.amount,
        month=target_month,
    )
    db.add(budget)
    db.commit()
    db.refresh(budget)
    response.status_code = status.HTTP_201_CREATED
    return budget


@router.get("/{budget_id}", response_model=BudgetResponse, summary="Get a single budget")
def get_budget_detail(
    budget_id: int,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    return _get_user_budget(db, budget_id, current_user.id)


@router.put("/{budget_id}", response_model=BudgetResponse, summary="Update a budget")
def put_budget(
    budget_id: int,
    payload: BudgetUpdate,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    budget = _get_user_budget(db, budget_id, current_user.id)
    if payload.category is not None:
        budget.category = payload.category.strip() or None
    if payload.amount is not None:
        budget.amount = payload.amount
    if payload.month is not None:
        budget.month = payload.month
    db.commit()
    db.refresh(budget)
    return budget


@router.patch("/{budget_id}", response_model=BudgetResponse, summary="Partially update a budget")
def patch_budget(
    budget_id: int,
    payload: BudgetUpdate,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    budget = _get_user_budget(db, budget_id, current_user.id)
    if "category" in payload.model_fields_set:
        budget.category = (payload.category or "").strip() or None
    if payload.amount is not None:
        budget.amount = payload.amount
    if payload.month is not None:
        budget.month = payload.month
    db.commit()
    db.refresh(budget)
    return budget


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a budget")
def delete_budget(
    budget_id: int,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    budget = _get_user_budget(db, budget_id, current_user.id)
    db.delete(budget)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
