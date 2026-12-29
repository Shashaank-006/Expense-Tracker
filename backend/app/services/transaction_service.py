import calendar
import csv
import io
import math
from datetime import date as date_type, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional, Tuple, Type, Union

from sqlalchemy import func, literal, or_, select, union_all
from sqlalchemy.orm import Session

from app.models.expense import Expense
from app.models.income import Income
from app.services.file_service import build_receipt_url

RecordModel = Union[Type[Income], Type[Expense]]


def _parse_decimal(raw: Optional[str]) -> Optional[Decimal]:
    if not raw:
        return None
    try:
        return Decimal(str(raw).strip())
    except (InvalidOperation, ValueError, TypeError):
        return None


def _parse_date(raw: Optional[str]) -> Optional[date_type]:
    if not raw:
        return None
    try:
        return date_type.fromisoformat(raw.strip())
    except ValueError:
        return None


def _month_bounds(month: Optional[str]) -> Optional[Tuple[date_type, date_type]]:
    if not month or len(month.strip()) != 7:
        return None
    try:
        year_str, month_str = month.strip().split("-")
        year, m = int(year_str), int(month_str)
        if not (1 <= m <= 12):
            return None
        last_day = calendar.monthrange(year, m)[1]
        return date_type(year, m, 1), date_type(year, m, last_day)
    except (ValueError, TypeError):
        return None


def apply_record_filters(
    stmt,
    model: RecordModel,
    *,
    search: Optional[str] = None,
    category: Optional[str] = None,
    month: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    min_amount: Optional[str] = None,
    max_amount: Optional[str] = None,
):
    if search and search.strip():
        term = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                model.title.ilike(term),
                model.description.ilike(term),
                model.category.ilike(term),
            )
        )
    if category and category.strip() and category.strip().lower() != "all":
        stmt = stmt.where(func.lower(model.category) == category.strip().lower())

    bounds = _month_bounds(month)
    if bounds:
        stmt = stmt.where(model.date >= bounds[0], model.date <= bounds[1])

    sd = _parse_date(start_date)
    if sd:
        stmt = stmt.where(model.date >= sd)

    ed = _parse_date(end_date)
    if ed:
        stmt = stmt.where(model.date <= ed)

    min_dec = _parse_decimal(min_amount)
    if min_dec is not None:
        stmt = stmt.where(model.amount >= min_dec)

    max_dec = _parse_decimal(max_amount)
    if max_dec is not None:
        stmt = stmt.where(model.amount <= max_dec)

    return stmt


def list_records(
    db: Session,
    model: RecordModel,
    user_id: int,
    *,
    search: Optional[str] = None,
    category: Optional[str] = None,
    month: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    min_amount: Optional[str] = None,
    max_amount: Optional[str] = None,
    page: Optional[int] = None,
    page_size: int = 10,
    base_url: Optional[str] = None,
):
    base_stmt = select(model).where(model.user_id == user_id)
    filtered_stmt = apply_record_filters(
        base_stmt,
        model,
        search=search,
        category=category,
        month=month,
        start_date=start_date,
        end_date=end_date,
        min_amount=min_amount,
        max_amount=max_amount,
    ).order_by(model.date.desc(), model.id.desc())

    def serialize(row) -> Dict[str, Any]:
        return {
            "id": row.id,
            "user_id": row.user_id,
            "title": row.title,
            "amount": float(row.amount),
            "category": row.category,
            "date": row.date,
            "description": row.description or "",
            "receipt": build_receipt_url(user_id, row.receipt, base_url=base_url),
            "created_at": row.created_at,
            "updated_at": row.updated_at,
        }

    if page is not None:
        page_num = max(1, page)
        size = min(100, max(1, page_size))
        count_stmt = select(func.count()).select_from(filtered_stmt.order_by(None).subquery())
        total_count = db.execute(count_stmt).scalar_one()
        total_pages = max(1, math.ceil(total_count / size)) if total_count else 1
        rows = (
            db.execute(filtered_stmt.offset((page_num - 1) * size).limit(size))
            .scalars()
            .all()
        )
        return {
            "count": total_count,
            "total_pages": total_pages,
            "current_page": page_num,
            "page_size": size,
            "has_next": page_num < total_pages,
            "has_previous": page_num > 1,
            "results": [serialize(r) for r in rows],
        }

    rows = db.execute(filtered_stmt).scalars().all()
    return [serialize(r) for r in rows]


def _filtered_totals(db: Session, model: RecordModel, user_id: int, filter_kwargs: dict) -> Tuple[Decimal, int]:
    stmt = select(
        func.coalesce(func.sum(model.amount), 0),
        func.count(model.id),
    ).where(model.user_id == user_id)
    stmt = apply_record_filters(stmt, model, **filter_kwargs)
    total_sum, total_count = db.execute(stmt).one()
    return Decimal(str(total_sum)), int(total_count)


def query_transactions(
    db: Session,
    user_id: int,
    *,
    txn_type: str = "all",
    search: Optional[str] = None,
    category: Optional[str] = None,
    month: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    min_amount: Optional[str] = None,
    max_amount: Optional[str] = None,
    sort_by: str = "date-desc",
    page: int = 1,
    page_size: int = 10,
    export_csv: bool = False,
    base_url: Optional[str] = None,
):
    normalized_type = (txn_type or "all").lower().strip()
    filter_kwargs = dict(
        search=search,
        category=category,
        month=month,
        start_date=start_date,
        end_date=end_date,
        min_amount=min_amount,
        max_amount=max_amount,
    )

    inc_select = apply_record_filters(
        select(
            Income.id.label("id"),
            literal("income").label("type"),
            Income.title.label("title"),
            Income.amount.label("amount"),
            Income.category.label("category"),
            Income.date.label("date"),
            Income.description.label("description"),
            Income.receipt.label("receipt"),
            Income.created_at.label("created_at"),
        ).where(Income.user_id == user_id),
        Income,
        **filter_kwargs,
    )

    exp_select = apply_record_filters(
        select(
            Expense.id.label("id"),
            literal("expense").label("type"),
            Expense.title.label("title"),
            Expense.amount.label("amount"),
            Expense.category.label("category"),
            Expense.date.label("date"),
            Expense.description.label("description"),
            Expense.receipt.label("receipt"),
            Expense.created_at.label("created_at"),
        ).where(Expense.user_id == user_id),
        Expense,
        **filter_kwargs,
    )

    if normalized_type == "income":
        combined_subq = inc_select.subquery()
        total_income, total_count = _filtered_totals(db, Income, user_id, filter_kwargs)
        total_expense = Decimal("0.00")
    elif normalized_type == "expense":
        combined_subq = exp_select.subquery()
        total_income = Decimal("0.00")
        total_expense, total_count = _filtered_totals(db, Expense, user_id, filter_kwargs)
    else:
        combined_subq = union_all(inc_select, exp_select).subquery()
        total_income, inc_count = _filtered_totals(db, Income, user_id, filter_kwargs)
        total_expense, exp_count = _filtered_totals(db, Expense, user_id, filter_kwargs)
        total_count = inc_count + exp_count

    order_map = {
        "date-desc": (combined_subq.c.date.desc(), combined_subq.c.created_at.desc()),
        "date-asc": (combined_subq.c.date.asc(), combined_subq.c.created_at.asc()),
        "amount-desc": (combined_subq.c.amount.desc(), combined_subq.c.date.desc()),
        "amount-asc": (combined_subq.c.amount.asc(), combined_subq.c.date.desc()),
    }
    order_clauses = order_map.get(sort_by, order_map["date-desc"])

    final_stmt = select(combined_subq).order_by(*order_clauses)

    if export_csv:
        rows = db.execute(final_stmt).mappings().all()
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            ["Type", "Title", "Amount", "Category", "Date", "Description", "Receipt URL", "Created At"]
        )
        for item in rows:
            receipt_url = (
                build_receipt_url(user_id, item["receipt"], base_url=base_url)
                if item["receipt"]
                else ""
            )
            writer.writerow(
                [
                    str(item["type"]).upper(),
                    item["title"],
                    float(item["amount"]),
                    item["category"],
                    item["date"].isoformat() if item["date"] else "",
                    item["description"] or "",
                    receipt_url,
                    item["created_at"].isoformat() if item["created_at"] else "",
                ]
            )
        filename = f"FinSight_Transactions_{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.csv"
        return buf.getvalue(), filename

    page_num = max(1, page)
    size = min(100, max(1, page_size))
    total_pages = max(1, math.ceil(total_count / size)) if total_count else 1

    rows = (
        db.execute(final_stmt.offset((page_num - 1) * size).limit(size))
        .mappings()
        .all()
    )

    results: List[Dict[str, Any]] = []
    for item in rows:
        results.append(
            {
                "id": item["id"],
                "type": item["type"],
                "title": item["title"],
                "amount": float(item["amount"]),
                "category": item["category"],
                "date": item["date"].isoformat() if item["date"] else None,
                "description": item["description"] or "",
                "receipt": build_receipt_url(user_id, item["receipt"], base_url=base_url),
                "created_at": item["created_at"].isoformat() if item["created_at"] else None,
            }
        )

    return {
        "count": total_count,
        "total_pages": total_pages,
        "current_page": page_num,
        "page_size": size,
        "has_next": page_num < total_pages,
        "has_previous": page_num > 1,
        "summary": {
            "filtered_income": float(total_income),
            "filtered_expense": float(total_expense),
            "filtered_net": float(total_income - total_expense),
            "total_count": total_count,
        },
        "results": results,
    }
