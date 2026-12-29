"""
One-off migration script to copy data from the legacy Django SQLite database (db.sqlite3)
into the new Alembic-managed FastAPI database (configured via DATABASE_URL).

Features:
- Skips users with empty emails (prints them clearly for review).
- Detects duplicate emails (keeps the latest user row or skips duplicates with a report).
- Preserves legacy Django pbkdf2_sha256 password hashes; they verify seamlessly and
  automatically upgrade to Argon2id on first login.
- Preserves incomes, expenses, budgets, and receipt relative paths.
- Supports --dry-run and --mark-verified flags.

Usage:
    python scripts/migrate_from_django.py --source db.sqlite3 --dry-run
    python scripts/migrate_from_django.py --source db.sqlite3 --mark-verified
"""
import argparse
import sqlite3
import sys
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select
from app.core.security import normalize_email
from app.database.session import SessionLocal
from app.models.budget import Budget
from app.models.expense import Expense
from app.models.income import Income
from app.models.user import User


def _parse_dt(raw):
    if not raw:
        return datetime.now(timezone.utc)
    if isinstance(raw, datetime):
        return raw if raw.tzinfo else raw.replace(tzinfo=timezone.utc)
    text = str(raw).replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(text)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.now(timezone.utc)


def _parse_date(raw):
    if isinstance(raw, date):
        return raw
    return date.fromisoformat(str(raw)[:10])


def migrate(source_path: Path, dry_run: bool = False, mark_verified: bool = False) -> None:
    if not source_path.is_file():
        raise FileNotFoundError(f"Source database not found: {source_path}")

    src = sqlite3.connect(str(source_path))
    src.row_factory = sqlite3.Row
    cur = src.cursor()

    profiles = {
        row["user_id"]: row
        for row in cur.execute("SELECT user_id, full_name, currency, currency_symbol FROM tracker_profile")
    }
    django_users = cur.execute(
        "SELECT id, username, email, password, is_active, date_joined FROM auth_user ORDER BY id ASC"
    ).fetchall()

    db = SessionLocal()
    user_id_map = {}
    skipped_empty = []
    skipped_dup = []

    try:
        seen_emails = {}
        for row in django_users:
            raw_email = (row["email"] or "").strip()
            if not raw_email:
                skipped_empty.append((row["id"], row["username"]))
                continue
            email = normalize_email(raw_email)
            if email in seen_emails:
                skipped_dup.append((row["id"], row["username"], email, seen_emails[email]))
                continue
            seen_emails[email] = row["id"]

            existing = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
            if existing is not None:
                user_id_map[row["id"]] = existing.id
                continue

            prof = profiles.get(row["id"])
            full_name = (prof["full_name"] if prof and prof["full_name"] else row["username"]).strip()
            currency = prof["currency"] if prof and prof["currency"] else "INR"
            currency_symbol = prof["currency_symbol"] if prof and prof["currency_symbol"] else "₹"
            joined = _parse_dt(row["date_joined"])

            user = User(
                email=email,
                full_name=full_name,
                password_hash=row["password"],  # Django pbkdf2_sha256 upgrades to Argon2id on login
                is_active=bool(row["is_active"]),
                is_verified=mark_verified,
                verified_at=datetime.now(timezone.utc) if mark_verified else None,
                currency=currency,
                currency_symbol=currency_symbol,
                created_at=joined,
                updated_at=joined,
            )
            db.add(user)
            db.flush()
            user_id_map[row["id"]] = user.id

        incomes_migrated = 0
        for row in cur.execute("SELECT * FROM tracker_income ORDER BY id ASC"):
            new_uid = user_id_map.get(row["user_id"])
            if not new_uid:
                continue
            db.add(
                Income(
                    user_id=new_uid,
                    title=row["title"] or row["category"],
                    amount=Decimal(str(row["amount"])),
                    category=row["category"],
                    date=_parse_date(row["date"]),
                    description=row["description"] or "",
                    receipt=row["receipt"] or None,
                    created_at=_parse_dt(row["created_at"]),
                    updated_at=_parse_dt(row["updated_at"]),
                )
            )
            incomes_migrated += 1

        expenses_migrated = 0
        for row in cur.execute("SELECT * FROM tracker_expense ORDER BY id ASC"):
            new_uid = user_id_map.get(row["user_id"])
            if not new_uid:
                continue
            db.add(
                Expense(
                    user_id=new_uid,
                    title=row["title"] or row["category"],
                    amount=Decimal(str(row["amount"])),
                    category=row["category"],
                    date=_parse_date(row["date"]),
                    description=row["description"] or "",
                    receipt=row["receipt"] or None,
                    created_at=_parse_dt(row["created_at"]),
                    updated_at=_parse_dt(row["updated_at"]),
                )
            )
            expenses_migrated += 1

        budgets_migrated = 0
        for row in cur.execute("SELECT * FROM tracker_budget ORDER BY id ASC"):
            new_uid = user_id_map.get(row["user_id"])
            if not new_uid:
                continue
            db.add(
                Budget(
                    user_id=new_uid,
                    category=row["category"] or None,
                    amount=Decimal(str(row["amount"])),
                    month=row["month"],
                    created_at=_parse_dt(row["created_at"]),
                    updated_at=_parse_dt(row["updated_at"]),
                )
            )
            budgets_migrated += 1

        if dry_run:
            db.rollback()
            print("[DRY RUN] Rolled back all changes.")
        else:
            db.commit()
            print("[SUCCESS] Migration committed.")

        print(f"Users mapped:      {len(user_id_map)}")
        print(f"Skipped empty:     {len(skipped_empty)} -> {skipped_empty}")
        print(f"Skipped duplicate: {len(skipped_dup)} -> {skipped_dup}")
        print(f"Incomes migrated:  {incomes_migrated}")
        print(f"Expenses migrated: {expenses_migrated}")
        print(f"Budgets migrated:  {budgets_migrated}")
    finally:
        db.close()
        src.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate legacy Django SQLite DB to FastAPI DB.")
    parser.add_argument("--source", default="db.sqlite3", help="Path to Django db.sqlite3")
    parser.add_argument("--dry-run", action="store_true", help="Simulate without committing")
    parser.add_argument(
        "--mark-verified",
        action="store_true",
        help="Mark migrated users as email-verified",
    )
    args = parser.parse_args()
    migrate(Path(args.source), dry_run=args.dry_run, mark_verified=args.mark_verified)
