from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    MessageResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    RegisterRequest,
    RegisterResponse,
    ResendVerificationRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserPublicResponse,
    VerifyEmailRequest,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    user = auth_service.register_user(db, payload)
    return RegisterResponse(
        message="Account created successfully. Please check your email to verify your account.",
        user=UserPublicResponse.model_validate(user),
    )


@router.post(
    "/verify-email",
    response_model=MessageResponse,
    summary="Verify email address using verification token",
)
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    auth_service.verify_email(db, payload.token)
    return MessageResponse(message="Email verified successfully. You can now sign in.")


@router.post(
    "/resend-verification",
    response_model=MessageResponse,
    summary="Resend email verification link",
)
def resend_verification(
    payload: ResendVerificationRequest, db: Session = Depends(get_db)
):
    auth_service.resend_verification_email(db, str(payload.email))
    return MessageResponse(
        message="If an unverified account exists for that email, a verification link has been sent."
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Sign in with email and password",
)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user, access_token, refresh_token = auth_service.authenticate_user(
        db, str(payload.email), payload.password
    )
    return TokenResponse(
        access=access_token,
        refresh=refresh_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserPublicResponse.model_validate(user),
    )


@router.post(
    "/token/refresh",
    response_model=RefreshTokenResponse,
    summary="Rotate refresh token and issue a new access token",
)
def refresh_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    new_access, new_refresh = auth_service.rotate_refresh_token(db, payload.refresh)
    return RefreshTokenResponse(
        access=new_access,
        refresh=new_refresh,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Revoke refresh token and log out",
)
def logout(payload: LogoutRequest, db: Session = Depends(get_db)):
    auth_service.logout_user(db, payload.refresh_token)
    return MessageResponse(message="Successfully logged out.")


@router.post(
    "/logout-all",
    response_model=MessageResponse,
    summary="Revoke all active refresh tokens for the current user",
)
def logout_all(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    auth_service.revoke_all_user_refresh_tokens(db, current_user.id)
    db.commit()
    return MessageResponse(message="All sessions have been signed out.")


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    summary="Request a password reset email",
)
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    auth_service.request_password_reset(db, str(payload.email))
    return MessageResponse(
        message="If an account exists for that email, a password reset link has been sent."
    )


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    summary="Reset password using a valid reset token",
)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    auth_service.reset_password(db, payload)
    return MessageResponse(
        message="Password reset successfully. Please sign in with your new password."
    )


@router.post(
    "/change-password",
    response_model=MessageResponse,
    summary="Change password for the currently authenticated user",
)
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    auth_service.change_password(
        db, current_user, payload.old_password, payload.new_password
    )
    return MessageResponse(message="Password changed successfully.")
