import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    ensure_utc,
    generate_opaque_token,
    hash_password,
    hash_token,
    normalize_email,
    verify_password,
)
from app.models.token import (
    EmailVerificationToken,
    PasswordResetToken,
    RefreshToken,
)
from app.models.user import User
from app.schemas.auth import (
    RegisterRequest,
    ResetPasswordRequest,
)
from app.services.email_service import EmailDeliveryError, email_service

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _issue_verification_token(db: Session, user: User) -> str:
    now = _utc_now()
    # Invalidate previous unused verification tokens for this user
    db.execute(
        update(EmailVerificationToken)
        .where(
            EmailVerificationToken.user_id == user.id,
            EmailVerificationToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    raw_token = generate_opaque_token(32)
    token_row = EmailVerificationToken(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        expires_at=now + timedelta(hours=settings.email_verification_expire_hours),
    )
    db.add(token_row)
    db.flush()
    return raw_token


def _issue_refresh_token(
    db: Session, user: User, family_id: Optional[str] = None
) -> Tuple[str, RefreshToken]:
    now = _utc_now()
    raw_token = generate_opaque_token(48)
    row = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        family_id=family_id or str(uuid.uuid4()),
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(row)
    db.flush()
    return raw_token, row


def revoke_all_user_refresh_tokens(db: Session, user_id: int) -> None:
    now = _utc_now()
    db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )


def revoke_token_family(db: Session, family_id: str) -> None:
    now = _utc_now()
    db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.family_id == family_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )


def register_user(db: Session, payload: RegisterRequest) -> User:
    email = normalize_email(str(payload.email))
    existing = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    user = User(
        email=email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    db.flush()

    raw_token = _issue_verification_token(db, user)
    db.commit()
    db.refresh(user)

    try:
        email_service.send_verification_email(user.email, user.full_name, raw_token)
    except EmailDeliveryError:
        logger.exception("Failed to send verification email to user_id=%s", user.id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Account created, but we could not send the verification email. Please try resending it.",
        )

    return user


def verify_email(db: Session, raw_token: str) -> User:
    token_hash = hash_token(raw_token.strip())
    record = db.execute(
        select(EmailVerificationToken).where(
            EmailVerificationToken.token_hash == token_hash
        )
    ).scalar_one_or_none()

    if record is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification token.",
        )

    if record.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This verification link has already been used.",
        )

    now = _utc_now()
    if ensure_utc(record.expires_at) <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This verification link has expired. Please request a new one.",
        )

    user = db.get(User, record.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account associated with this token no longer exists.",
        )

    record.used_at = now
    user.is_verified = True
    user.verified_at = now

    # Invalidate any other outstanding verification tokens for this user
    db.execute(
        update(EmailVerificationToken)
        .where(
            EmailVerificationToken.user_id == user.id,
            EmailVerificationToken.used_at.is_(None),
            EmailVerificationToken.id != record.id,
        )
        .values(used_at=now)
    )
    db.commit()
    db.refresh(user)
    return user


def resend_verification_email(db: Session, email: str) -> None:
    """Silently handle unknown or already-verified addresses to avoid account enumeration."""
    normalized = normalize_email(email)
    user = db.execute(select(User).where(User.email == normalized)).scalar_one_or_none()
    if user is None or not user.is_active or user.is_verified:
        return

    # Simple cooldown check to prevent email flooding
    latest = db.execute(
        select(EmailVerificationToken)
        .where(EmailVerificationToken.user_id == user.id)
        .order_by(EmailVerificationToken.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    now = _utc_now()
    if latest is not None:
        elapsed = (now - ensure_utc(latest.created_at)).total_seconds()
        if elapsed < settings.resend_verification_cooldown_seconds:
            return

    raw_token = _issue_verification_token(db, user)
    db.commit()

    try:
        email_service.send_verification_email(user.email, user.full_name, raw_token)
    except EmailDeliveryError:
        logger.exception("Failed to resend verification email to user_id=%s", user.id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to send verification email right now. Please try again later.",
        )


def authenticate_user(db: Session, email: str, password: str) -> Tuple[User, str, str]:
    normalized = normalize_email(email)
    user = db.execute(select(User).where(User.email == normalized)).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    is_valid, needs_rehash = verify_password(password, user.password_hash)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated.",
        )

    if settings.require_email_verification and not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email address before logging in.",
        )

    if needs_rehash:
        user.password_hash = hash_password(password)

    access_token, _ = create_access_token(user.id, user.email)
    raw_refresh, _ = _issue_refresh_token(db, user)
    db.commit()
    db.refresh(user)
    return user, access_token, raw_refresh


def rotate_refresh_token(db: Session, raw_refresh_token: str) -> Tuple[str, str]:
    token_hash = hash_token(raw_refresh_token.strip())
    record = db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    ).scalar_one_or_none()

    if record is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )

    # Reuse detection: revoked token presented again -> compromise -> revoke whole family
    if record.revoked_at is not None:
        revoke_token_family(db, record.family_id)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked. Please sign in again.",
        )

    now = _utc_now()
    if ensure_utc(record.expires_at) <= now:
        record.revoked_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired. Please sign in again.",
        )

    user = db.get(User, record.user_id)
    if user is None or not user.is_active:
        record.revoked_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is no longer active.",
        )

    new_access, _ = create_access_token(user.id, user.email)
    new_raw_refresh, new_row = _issue_refresh_token(db, user, family_id=record.family_id)

    record.revoked_at = now
    record.replaced_by_id = new_row.id
    db.commit()
    return new_access, new_raw_refresh


def logout_user(db: Session, raw_refresh_token: Optional[str]) -> None:
    if not raw_refresh_token:
        return
    token_hash = hash_token(raw_refresh_token.strip())
    record = db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    ).scalar_one_or_none()
    if record is not None and record.revoked_at is None:
        record.revoked_at = _utc_now()
        db.commit()


def request_password_reset(db: Session, email: str) -> None:
    """Silently return if email is unknown/inactive to avoid account enumeration."""
    normalized = normalize_email(email)
    user = db.execute(select(User).where(User.email == normalized)).scalar_one_or_none()
    if user is None or not user.is_active:
        return

    now = _utc_now()
    db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=now)
    )

    raw_token = generate_opaque_token(32)
    reset_row = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        expires_at=now + timedelta(minutes=settings.password_reset_expire_minutes),
    )
    db.add(reset_row)
    db.commit()

    try:
        email_service.send_password_reset_email(user.email, user.full_name, raw_token)
    except EmailDeliveryError:
        logger.exception("Failed to send password reset email to user_id=%s", user.id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to send password reset email right now. Please try again later.",
        )


def reset_password(db: Session, payload: ResetPasswordRequest) -> None:
    token_hash = hash_token(payload.token.strip())
    record = db.execute(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    ).scalar_one_or_none()

    if record is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid password reset token.",
        )

    if record.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link has already been used.",
        )

    now = _utc_now()
    if ensure_utc(record.expires_at) <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This password reset link has expired. Please request a new one.",
        )

    user = db.get(User, record.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to reset password for this account.",
        )

    user.password_hash = hash_password(payload.new_password)
    record.used_at = now

    # Invalidate all other reset tokens and revoke all refresh tokens
    db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.id != record.id,
        )
        .values(used_at=now)
    )
    revoke_all_user_refresh_tokens(db, user.id)
    db.commit()

    try:
        email_service.send_password_changed_email(user.email, user.full_name)
    except EmailDeliveryError:
        logger.warning("Password changed confirmation email failed for user_id=%s", user.id)


def change_password(db: Session, user: User, old_password: str, new_password: str) -> None:
    is_valid, _ = verify_password(old_password, user.password_hash)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect current password.",
        )

    if old_password == new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from your current password.",
        )

    user.password_hash = hash_password(new_password)
    revoke_all_user_refresh_tokens(db, user.id)
    db.commit()

    try:
        email_service.send_password_changed_email(user.email, user.full_name)
    except EmailDeliveryError:
        logger.warning("Password changed confirmation email failed for user_id=%s", user.id)
