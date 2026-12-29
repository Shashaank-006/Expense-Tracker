from typing import Optional

import jwt
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token, decode_receipt_access_token
from app.database.session import get_db
from app.models.expense import Expense
from app.models.income import Income
from app.services.file_service import MEDIA_TYPE_BY_EXT, resolve_safe_media_path

router = APIRouter(prefix="/receipts", tags=["Receipts"])
optional_bearer = HTTPBearer(auto_error=False)


def _owner_has_receipt(db: Session, user_id: int, relative_path: str) -> bool:
    inc = db.execute(
        select(Income.id).where(Income.user_id == user_id, Income.receipt == relative_path)
    ).scalar_one_or_none()
    if inc is not None:
        return True
    exp = db.execute(
        select(Expense.id).where(Expense.user_id == user_id, Expense.receipt == relative_path)
    ).scalar_one_or_none()
    return exp is not None


@router.get(
    "/file/{file_path:path}",
    summary="Serve a user-owned receipt file (via scoped receipt token or Bearer JWT)",
)
def serve_receipt(
    file_path: str,
    token: Optional[str] = Query(default=None),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(optional_bearer),
    db: Session = Depends(get_db),
):
    clean_rel = file_path.replace("\\", "/").lstrip("/")
    user_id: Optional[int] = None

    if token:
        try:
            payload = decode_receipt_access_token(token)
            if payload.get("path") != clean_rel:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Receipt token does not match the requested file.",
                )
            user_id = int(payload["sub"])
        except (jwt.PyJWTError, ValueError, TypeError):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired receipt access token.",
            )
    elif credentials and credentials.scheme.lower() == "bearer":
        try:
            payload = decode_access_token(credentials.credentials)
            user_id = int(payload["sub"])
        except (jwt.PyJWTError, ValueError, TypeError):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired authentication token.",
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to view receipts.",
        )

    if not _owner_has_receipt(db, user_id, clean_rel):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Receipt file not found.",
        )

    resolved = resolve_safe_media_path(clean_rel)
    if resolved is None or not resolved.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Receipt file not found.",
        )

    media_type = MEDIA_TYPE_BY_EXT.get(resolved.suffix.lower(), "application/octet-stream")
    return FileResponse(
        path=resolved,
        media_type=media_type,
        headers={"X-Content-Type-Options": "nosniff"},
    )
