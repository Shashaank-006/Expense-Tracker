from typing import List, Optional, Union

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_verified_user
from app.database.session import get_db
from app.models.income import Income
from app.models.user import User
from app.schemas.income import IncomeResponse, PaginatedIncomeResponse
from app.services.file_service import build_receipt_url, delete_receipt_file, save_receipt_file
from app.services.transaction_service import list_records
from app.utils.request_parsers import parse_record_request

router = APIRouter(prefix="/incomes", tags=["Incomes"])


def _serialize_income(row: Income, request: Request) -> IncomeResponse:
    base_url = str(request.base_url).rstrip("/")
    return IncomeResponse(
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
    response_model=Union[PaginatedIncomeResponse, List[IncomeResponse]],
    summary="List incomes for the authenticated user",
)
def get_incomes(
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
        Income,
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
    response_model=IncomeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an income record (JSON or multipart with receipt)",
)
async def create_income(
    request: Request,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    fields, receipt_upload, _ = await parse_record_request(request, partial=False)
    receipt_rel_path = await save_receipt_file(receipt_upload) if receipt_upload else None

    income = Income(
        user_id=current_user.id,
        title=fields["title"],
        amount=fields["amount"],
        category=fields["category"],
        date=fields["date"],
        description=fields.get("description", ""),
        receipt=receipt_rel_path,
    )
    db.add(income)
    db.commit()
    db.refresh(income)
    return _serialize_income(income, request)


def _get_user_income(db: Session, income_id: int, user_id: int) -> Income:
    income = db.execute(
        select(Income).where(Income.id == income_id, Income.user_id == user_id)
    ).scalar_one_or_none()
    if income is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Income record not found.",
        )
    return income


@router.get("/{income_id}", response_model=IncomeResponse, summary="Get a single income record")
def get_income_detail(
    income_id: int,
    request: Request,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    income = _get_user_income(db, income_id, current_user.id)
    return _serialize_income(income, request)


@router.put("/{income_id}", response_model=IncomeResponse, summary="Replace an income record")
async def put_income(
    income_id: int,
    request: Request,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    income = _get_user_income(db, income_id, current_user.id)
    fields, receipt_upload, clear_receipt = await parse_record_request(request, partial=False)

    old_receipt = income.receipt
    for key, val in fields.items():
        setattr(income, key, val)

    if receipt_upload:
        income.receipt = await save_receipt_file(receipt_upload)
        if old_receipt:
            delete_receipt_file(old_receipt)
    elif clear_receipt and old_receipt:
        income.receipt = None
        delete_receipt_file(old_receipt)

    db.commit()
    db.refresh(income)
    return _serialize_income(income, request)


@router.patch("/{income_id}", response_model=IncomeResponse, summary="Partially update an income record")
async def patch_income(
    income_id: int,
    request: Request,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    income = _get_user_income(db, income_id, current_user.id)
    fields, receipt_upload, clear_receipt = await parse_record_request(request, partial=True)

    old_receipt = income.receipt
    for key, val in fields.items():
        setattr(income, key, val)

    if receipt_upload:
        income.receipt = await save_receipt_file(receipt_upload)
        if old_receipt:
            delete_receipt_file(old_receipt)
    elif clear_receipt and old_receipt:
        income.receipt = None
        delete_receipt_file(old_receipt)

    db.commit()
    db.refresh(income)
    return _serialize_income(income, request)


@router.delete(
    "/{income_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an income record and its receipt file",
)
def delete_income(
    income_id: int,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
):
    income = _get_user_income(db, income_id, current_user.id)
    old_receipt = income.receipt
    db.delete(income)
    db.commit()
    if old_receipt:
        delete_receipt_file(old_receipt)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
