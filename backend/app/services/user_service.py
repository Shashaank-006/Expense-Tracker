import logging
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import normalize_email
from app.models.user import User
from app.schemas.user import UserProfileUpdate
from app.services.auth_service import _issue_verification_token
from app.services.email_service import EmailDeliveryError, email_service

logger = logging.getLogger(__name__)


def update_user_profile(db: Session, user: User, payload: UserProfileUpdate) -> User:
    email_changed = False

    if payload.email is not None:
        normalized_email = normalize_email(str(payload.email))
        if normalized_email != user.email:
            existing = db.execute(
                select(User).where(User.email == normalized_email, User.id != user.id)
            ).scalar_one_or_none()
            if existing is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="An account with this email address already exists.",
                )
            user.email = normalized_email
            user.is_verified = False
            user.verified_at = None
            email_changed = True

    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.currency is not None:
        user.currency = payload.currency
    if payload.currency_symbol is not None:
        user.currency_symbol = payload.currency_symbol

    raw_verification_token = None
    if email_changed:
        raw_verification_token = _issue_verification_token(db, user)

    db.commit()
    db.refresh(user)

    if email_changed and raw_verification_token:
        try:
            email_service.send_verification_email(
                user.email, user.full_name, raw_verification_token
            )
        except EmailDeliveryError:
            logger.exception("Failed to send re-verification email to user_id=%s", user.id)

    return user
