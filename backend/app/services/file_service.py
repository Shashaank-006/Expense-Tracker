import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings
from app.core.security import create_receipt_access_token

ALLOWED_RECEIPT_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}

MEDIA_TYPE_BY_EXT = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
}


def get_media_root() -> Path:
    return Path(settings.media_root).resolve()


def _matches_magic_bytes(ext: str, header: bytes) -> bool:
    if not header:
        return False
    if ext in {".jpg", ".jpeg"}:
        return header.startswith(b"\xff\xd8\xff")
    if ext == ".png":
        return header.startswith(b"\x89PNG\r\n\x1a\n")
    if ext == ".webp":
        return len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    if ext == ".pdf":
        return header.startswith(b"%PDF")
    return False


async def save_receipt_file(upload: UploadFile) -> str:
    """Validate and save a receipt upload under media/receipts/YYYY/MM/<uuid>.<ext>."""
    filename = upload.filename or ""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_RECEIPT_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "receipt": f"Unsupported file format '{ext}'. Allowed formats: JPG, JPEG, PNG, WEBP, PDF."
            },
        )

    content = await upload.read()
    if len(content) > settings.max_receipt_size_bytes:
        max_mb = settings.max_receipt_size_bytes // (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"receipt": f"Receipt file size cannot exceed {max_mb}MB."},
        )

    if len(content) == 0 or not _matches_magic_bytes(ext, content[:16]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"receipt": "Invalid or corrupted receipt file content."},
        )

    now = datetime.now(timezone.utc)
    rel_dir = Path("receipts") / f"{now.year:04d}" / f"{now.month:02d}"
    target_dir = (get_media_root() / rel_dir).resolve()
    if not str(target_dir).startswith(str(get_media_root())):
        raise HTTPException(status_code=400, detail={"receipt": "Invalid upload destination."})
    target_dir.mkdir(parents=True, exist_ok=True)

    unique_name = f"{uuid.uuid4().hex}{ext}"
    target_path = target_dir / unique_name
    target_path.write_bytes(content)

    # Return normalized POSIX-style relative path inside MEDIA_ROOT
    return (rel_dir / unique_name).as_posix()


def resolve_safe_media_path(relative_path: str) -> Optional[Path]:
    """Resolve a relative path safely inside MEDIA_ROOT to block path traversal."""
    if not relative_path:
        return None
    root = get_media_root()
    candidate = (root / relative_path.replace("\\", "/")).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return None
    return candidate


def delete_receipt_file(relative_path: Optional[str]) -> None:
    """Safely delete a stored receipt file if it exists."""
    if not relative_path:
        return
    resolved = resolve_safe_media_path(relative_path)
    if resolved and resolved.is_file():
        try:
            os.remove(resolved)
        except OSError:
            pass


def build_receipt_url(user_id: int, relative_path: Optional[str], base_url: Optional[str] = None) -> Optional[str]:
    """Build a short-lived signed receipt URL scoped to the owning user and file path."""
    if not relative_path:
        return None
    clean_rel = relative_path.replace("\\", "/").lstrip("/")
    token = create_receipt_access_token(user_id=user_id, relative_path=clean_rel)
    origin = (base_url or settings.backend_url).rstrip("/")
    return f"{origin}{settings.api_v1_prefix}/receipts/file/{clean_rel}?token={token}"
