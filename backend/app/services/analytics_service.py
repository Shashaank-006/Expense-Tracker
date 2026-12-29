import calendar
from datetime import date as date_type, datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.budget import Budget
from app.models.expense import Expense
from app.models.income import Income
from app.services.file_service import build_receipt_url


def _month_bounds(month_str: str):
    year, month = int(month_str[:4]), int(month_str[5:7])
    last_day = calendar.monthrange(year, month)[1]
    return date_type(year, month, 1), date_type(year, month, last_day)


def get_analytics_summary(
    db: Session,
    user_id: int,
    *,
    month: Optional[str] = None,
    filter_by_month: bool = True,
    base_url: Optional[str] = None,
):
    today = datetime.now(timezone.utc).date()
    selected_month = month.strip() if month else today.strftime("%Y-%m")
    try:
        m_start, m_end = _month_bounds(selected_month)
    except (ValueError, IndexError):
        selected_month = today.strftime("%Y-%m")
        m_start, m_end = _month_bounds(selected_month)

    # All-time totals
    total_income = Decimal(
        str(
            db.execute(
                select(func.coalesce(func.sum(Income.amount), 0)).where(Income.user_id == user_id)
            ).scalar_one()
        )
    )
    total_expense = Decimal(
        str(
            db.execute(
                select(func.coalesce(func.sum(Expense.amount), 0)).where(Expense.user_id == user_id)
            ).scalar_one()
        )
    )
    total_balance = total_income - total_expense
    savings_rate = (
        round(float((total_balance / total_income) * 100), 1)
        if total_income > 0
        else 0.0
    )

    # Selected month totals
    month_income = Decimal(
        str(
            db.execute(
                select(func.coalesce(func.sum(Income.amount), 0)).where(
                    Income.user_id == user_id,
                    Income.date >= m_start,
                    Income.date <= m_end,
                )
            ).scalar_one()
        )
    )
    month_expense = Decimal(
        str(
            db.execute(
                select(func.coalesce(func.sum(Expense.amount), 0)).where(
                    Expense.user_id == user_id,
                    Expense.date >= m_start,
                    Expense.date <= m_end,
                )
            ).scalar_one()
        )
    )
    month_balance = month_income - month_expense

    # Category expenses breakdown
    cat_exp_stmt = select(
        Expense.category,
        func.coalesce(func.sum(Expense.amount), 0).label("total"),
        func.count(Expense.id).label("count"),
    ).where(Expense.user_id == user_id)
    if filter_by_month:
        cat_exp_stmt = cat_exp_stmt.where(Expense.date >= m_start, Expense.date <= m_end)
    cat_exp_rows = db.execute(
        cat_exp_stmt.group_by(Expense.category).order_by(func.sum(Expense.amount).desc())
    ).all()

    cat_total_sum = sum((Decimal(str(r.total)) for r in cat_exp_rows), Decimal("0"))
    divisor = cat_total_sum if cat_total_sum > 0 else Decimal("1")
    category_expenses = [
        {
            "category": r.category,
            "total": float(r.total),
            "count": int(r.count),
            "percentage": round(float((Decimal(str(r.total)) / divisor) * 100), 1),
        }
        for r in cat_exp_rows
    ]

    # Category incomes breakdown
    cat_inc_stmt = select(
        Income.category,
        func.coalesce(func.sum(Income.amount), 0).label("total"),
        func.count(Income.id).label("count"),
    ).where(Income.user_id == user_id)
    if filter_by_month:
        cat_inc_stmt = cat_inc_stmt.where(Income.date >= m_start, Income.date <= m_end)
    cat_inc_rows = db.execute(
        cat_inc_stmt.group_by(Income.category).order_by(func.sum(Income.amount).desc())
    ).all()
    category_incomes = [
        {"category": r.category, "total": float(r.total), "count": int(r.count)}
        for r in cat_inc_rows
    ]

    # Monthly cashflow trend (last 6 active months, always including current month)
    inc_dates = db.execute(select(Income.date).where(Income.user_id == user_id)).scalars().all()
    exp_dates = db.execute(select(Expense.date).where(Expense.user_id == user_id)).scalars().all()

    months_set = {today.strftime("%Y-%m")}
    for d in inc_dates:
        if d:
            months_set.add(d.strftime("%Y-%m"))
    for d in exp_dates:
        if d:
            months_set.add(d.strftime("%Y-%m"))
    sorted_months = sorted(months_set)[-6:]

    monthly_cashflow = []
    for m_key in sorted_months:
        ms, me = _month_bounds(m_key)
        inc_val = Decimal(
            str(
                db.execute(
                    select(func.coalesce(func.sum(Income.amount), 0)).where(
                        Income.user_id == user_id,
                        Income.date >= ms,
                        Income.date <= me,
                    )
                ).scalar_one()
            )
        )
        exp_val = Decimal(
            str(
                db.execute(
                    select(func.coalesce(func.sum(Expense.amount), 0)).where(
                        Expense.user_id == user_id,
                        Expense.date >= ms,
                        Expense.date <= me,
                    )
                ).scalar_one()
            )
        )
        monthly_cashflow.append(
            {
                "month": m_key,
                "income": float(inc_val),
                "expense": float(exp_val),
                "net": float(inc_val - exp_val),
            }
        )

    # Budgets overview for selected month
    budgets = (
        db.execute(
            select(Budget)
            .where(Budget.user_id == user_id, Budget.month == selected_month)
            .order_by(Budget.category.asc())
        )
        .scalars()
        .all()
    )
    overall_budget = None
    category_budgets = []

    for b in budgets:
        limit_amt = Decimal(str(b.amount))
        if not b.category:
            overall_budget = {
                "id": b.id,
                "amount": float(limit_amt),
                "spent": float(month_expense),
                "remaining": float(limit_amt - month_expense),
                "percentage": round(float((month_expense / limit_amt) * 100), 1)
                if limit_amt > 0
                else 0.0,
            }
        else:
            cat_spent_stmt = select(func.coalesce(func.sum(Expense.amount), 0)).where(
                Expense.user_id == user_id,
                Expense.category == b.category,
            )
            if filter_by_month:
                cat_spent_stmt = cat_spent_stmt.where(
                    Expense.date >= m_start, Expense.date <= m_end
                )
            cat_spent = Decimal(str(db.execute(cat_spent_stmt).scalar_one()))
            category_budgets.append(
                {
                    "id": b.id,
                    "category": b.category,
                    "amount": float(limit_amt),
                    "spent": float(cat_spent),
                    "remaining": float(limit_amt - cat_spent),
                    "percentage": round(float((cat_spent / limit_amt) * 100), 1)
                    if limit_amt > 0
                    else 0.0,
                }
            )

    # Recent combined transactions (latest 10)
    recent_incomes = (
        db.execute(
            select(Income)
            .where(Income.user_id == user_id)
            .order_by(Income.date.desc(), Income.id.desc())
            .limit(10)
        )
        .scalars()
        .all()
    )
    recent_expenses = (
        db.execute(
            select(Expense)
            .where(Expense.user_id == user_id)
            .order_by(Expense.date.desc(), Expense.id.desc())
            .limit(10)
        )
        .scalars()
        .all()
    )

    combined = []
    for inc in recent_incomes:
        combined.append(
            {
                "id": inc.id,
                "type": "income",
                "title": inc.title,
                "amount": float(inc.amount),
                "category": inc.category,
                "date": inc.date.isoformat(),
                "description": inc.description or "",
                "receipt": build_receipt_url(user_id, inc.receipt, base_url=base_url),
                "created_at": inc.created_at.isoformat() if inc.created_at else None,
            }
        )
    for exp in recent_expenses:
        combined.append(
            {
                "id": exp.id,
                "type": "expense",
                "title": exp.title,
                "amount": float(exp.amount),
                "category": exp.category,
                "date": exp.date.isoformat(),
                "description": exp.description or "",
                "receipt": build_receipt_url(user_id, exp.receipt, base_url=base_url),
                "created_at": exp.created_at.isoformat() if exp.created_at else None,
            }
        )
    combined.sort(key=lambda x: (x["date"], x["created_at"] or ""), reverse=True)
    recent_transactions = combined[:10]

    total_inc_count = db.execute(
        select(func.count(Income.id)).where(Income.user_id == user_id)
    ).scalar_one()
    total_exp_count = db.execute(
        select(func.count(Expense.id)).where(Expense.user_id == user_id)
    ).scalar_one()

    return {
        "summary": {
            "total_income": float(total_income),
            "total_expense": float(total_expense),
            "total_balance": float(total_balance),
            "savings_rate": savings_rate,
            "month_income": float(month_income),
            "month_expense": float(month_expense),
            "month_balance": float(month_balance),
            "selected_month": selected_month,
            "total_transactions_count": int(total_inc_count + total_exp_count),
        },
        "category_expenses": category_expenses,
        "category_incomes": category_incomes,
        "monthly_cashflow": monthly_cashflow,
        "budget_overview": {
            "overall": overall_budget,
            "categories": category_budgets,
        },
        "recent_transactions": recent_transactions,
    }
