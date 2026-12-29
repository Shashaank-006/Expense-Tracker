from datetime import date as date_type
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, Optional, Tuple

from fastapi import HTTPException, Request, UploadFile, status


def _parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in {"true", "1", "yes", "on"}


def _parse_amount(value: Any) -> Decimal:
    try:
        amt = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"amount": "Please provide a valid numeric amount."},
        )
    if amt <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"amount": "Amount must be greater than zero."},
        )
    return amt.quantize(Decimal("0.01"))


def _parse_date(value: Any) -> date_type:
    try:
        return date_type.fromisoformat(str(value).strip())
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"date": "Date must be in YYYY-MM-DD format."},
        )


async def parse_record_request(
    request: Request, *, partial: bool = False
) -> Tuple[Dict[str, Any], Optional[UploadFile], bool]:
    """
    Parse either application/json or multipart/form-data payloads for Income/Expense CRUD.
    Returns (fields_dict, receipt_upload_or_None, clear_receipt_bool).
    """
    content_type = request.headers.get("content-type", "").lower()
    receipt_upload: Optional[UploadFile] = None

    if "multipart/form-data" in content_type or "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        raw = {key: form.get(key) for key in form.keys()}
        maybe_file = form.get("receipt")
        if maybe_file is not None and hasattr(maybe_file, "filename") and maybe_file.filename:
            receipt_upload = maybe_file
    else:
        try:
            raw = await request.json()
            if not isinstance(raw, dict):
                raise ValueError("Expected JSON object")
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid request body. Expected JSON object or multipart form data.",
            )

    clear_receipt = _parse_bool(raw.get("clear_receipt"))
    fields: Dict[str, Any] = {}
    errors: Dict[str, str] = {}

    if not partial or "title" in raw:
        title = str(raw.get("title") or "").strip()
        if not title:
            errors["title"] = "Title is required."
        elif len(title) > 150:
            errors["title"] = "Title cannot exceed 150 characters."
        else:
            fields["title"] = title

    if not partial or "amount" in raw:
        if raw.get("amount") in (None, ""):
            errors["amount"] = "Amount is required."
        else:
            fields["amount"] = _parse_amount(raw.get("amount"))

    if not partial or "category" in raw:
        category = str(raw.get("category") or "").strip()
        if not category:
            errors["category"] = "Category is required."
        elif len(category) > 50:
            errors["category"] = "Category cannot exceed 50 characters."
        else:
            fields["category"] = category

    if not partial or "date" in raw:
        if not raw.get("date"):
            errors["date"] = "Date is required."
        else:
            fields["date"] = _parse_date(raw.get("date"))

    if "description" in raw:
        fields["description"] = str(raw.get("description") or "")
    elif not partial:
        fields["description"] = ""

    if errors:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=errors)

    return fields, receipt_upload, clear_receipt
