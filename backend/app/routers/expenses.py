from typing import List, Optional, Union

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_verified_user
from app.database.session import get_db
from app.models.expense import Expense
from app.models.user import User
from app.schemas.expense import ExpenseResponse, PaginatedExpenseResponse
from app.services.file_service import build_receipt_url, delete_receipt_file, save_receipt_file
from app.services.transaction_service import list_records
from app.utils.request_parsers import parse_record_request

router = APIRouter(prefix="/expenses", tags=["Expenses"])


def _serialize_expense(row: Expense, request: Request) -> ExpenseResponse:
    base_url = str(request.base_url).rstrip("/")
    return ExpenseResponse(
        id=row.id,
        user_id=row.user_id,
        title=row.title,
        amount=float(row.amount),
        category=row.category,
        date=row.date,
        description=row.description or "",
        receipt=build_receipt_url(row.user_id, row.receipt, base_url=base_url),
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.get(
    "",
    response_model=Union[PaginatedExpenseResponse, List[ExpenseResponse]],
    summary="List expenses for the authenticated user",
)
def get_expenses(
    request: Request,
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    month: Optional[str] = Query(default=None),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    min_amount: Optional[str] = Query(default=None),
    max_amount: Optional[str] = Query(default=None),
    page: Optional[int] = Query(default=None, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    return list_records(
        db,
        Expense,
        current_user.id,
        search=search,
        category=category,
        month=month,
        start_date=start_date,
        end_date=end_date,
        min_amount=min_amount,
        max_amount=max_amount,
        page=page,
        page_size=page_size,
        base_url=str(request.base_url).rstrip("/"),
    )


@router.post(
    "",
    response_model=ExpenseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an expense record (JSON or multipart with receipt)",
)
async def create_expense(
    request: Request,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    fields, receipt_upload, _ = await parse_record_request(request, partial=False)
    receipt_rel_path = await save_receipt_file(receipt_upload) if receipt_upload else None

    expense = Expense(
        user_id=current_user.id,
        title=fields["title"],
        amount=fields["amount"],
        category=fields["category"],
        date=fields["date"],
        description=fields.get("description", ""),
        receipt=receipt_rel_path,
    )
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return _serialize_expense(expense, request)


def _get_user_expense(db: Session, expense_id: int, user_id: int) -> Expense:
    expense = db.execute(
        select(Expense).where(Expense.id == expense_id, Expense.user_id == user_id)
    ).scalar_one_or_none()
    if expense is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense record not found.",
        )
    return expense


@router.get("/{expense_id}", response_model=ExpenseResponse, summary="Get a single expense record")
def get_expense_detail(
    expense_id: int,
    request: Request,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    expense = _get_user_expense(db, expense_id, current_user.id)
    return _serialize_expense(expense, request)


@router.put("/{expense_id}", response_model=ExpenseResponse, summary="Replace an expense record")
async def put_expense(
    expense_id: int,
    request: Request,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    expense = _get_user_expense(db, expense_id, current_user.id)
    fields, receipt_upload, clear_receipt = await parse_record_request(request, partial=False)

    old_receipt = expense.receipt
    for key, val in fields.items():
        setattr(expense, key, val)

    if receipt_upload:
        expense.receipt = await save_receipt_file(receipt_upload)
        if old_receipt:
            delete_receipt_file(old_receipt)
    elif clear_receipt and old_receipt:
        expense.receipt = None
        delete_receipt_file(old_receipt)

    db.commit()
    db.refresh(expense)
    return _serialize_expense(expense, request)


@router.patch("/{expense_id}", response_model=ExpenseResponse, summary="Partially update an expense record")
async def patch_expense(
    expense_id: int,
    request: Request,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    expense = _get_user_expense(db, expense_id, current_user.id)
    fields, receipt_upload, clear_receipt = await parse_record_request(request, partial=True)

    old_receipt = expense.receipt
    for key, val in fields.items():
        setattr(expense, key, val)

    if receipt_upload:
        expense.receipt = await save_receipt_file(receipt_upload)
        if old_receipt:
            delete_receipt_file(old_receipt)
    elif clear_receipt and old_receipt:
        expense.receipt = None
        delete_receipt_file(old_receipt)

    db.commit()
    db.refresh(expense)
    return _serialize_expense(expense, request)


@router.delete(
    "/{expense_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an expense record and its receipt file",
)
def delete_expense(
    expense_id: int,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    expense = _get_user_expense(db, expense_id, current_user.id)
    old_receipt = expense.receipt
    db.delete(expense)
    db.commit()
    if old_receipt:
        delete_receipt_file(old_receipt)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
