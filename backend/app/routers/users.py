from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.user import UserProfileResponse, UserProfileUpdate
from app.services.user_service import update_user_profile

router = APIRouter(prefix="/users", tags=["Users & Profile"])


def _to_profile_response(user: User) -> UserProfileResponse:
    return UserProfileResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_verified=user.is_verified,
        verified_at=user.verified_at,
        currency=user.currency,
        currency_symbol=user.currency_symbol,
        date_joined=user.created_at,
    )


@router.get("/profile", response_model=UserProfileResponse, summary="Get current user profile")
def get_profile(current_user: User = Depends(get_current_user)):
    return _to_profile_response(current_user)


@router.put("/profile", response_model=UserProfileResponse, summary="Update current user profile")
def put_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    updated = update_user_profile(db, current_user, payload)
    return _to_profile_response(updated)


@router.patch("/profile", response_model=UserProfileResponse, summary="Partially update current user profile")
def patch_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    updated = update_user_profile(db, current_user, payload)
    return _to_profile_response(updated)
