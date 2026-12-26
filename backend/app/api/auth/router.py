import time
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth.schemas import (
    LoginRequest,
    MfaLoginRequest,
    PasswordChangeRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.core.deps import get_current_user, get_db
from app.core.exceptions import Conflict, Forbidden, RateLimited, Unauthorized, ValidationError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    session_is_current,
    verify_password,
)
from app.models.user import User, UserRole
from app.services import audit, one_time_tokens, totp
from app.services.email import send_password_reset_email, send_verification_email
from app.services.rate_limit import allow

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse)
async def register(
    body: RegisterRequest,
    background: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.email == body.email))
    if result.scalar_one_or_none():
        raise Conflict("Email already registered")

    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        role=UserRole.manufacturer,
        is_active=True,
    )
    db.add(user)
    await db.flush()

    # Send verification email in background
    verify_token = create_access_token(str(user.id), token_type="email_verify", ttl_hours=24)
    background.add_task(send_verification_email, body.email, verify_token)

    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id)),
    )


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if not user or not user.password_hash:
        raise Unauthorized("Invalid email or password")

    if not verify_password(body.password, user.password_hash):
        raise Unauthorized("Invalid email or password")

    if not user.is_active:
        raise Unauthorized("Account is disabled")

    if user.totp_enabled_at:
        # Password OK; the session is only issued after the 2-step code.
        return TokenResponse(
            mfa_required=True,
            mfa_token=create_access_token(str(user.id), token_type="mfa_pending", ttl_hours=5 / 60),
        )

    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id)),
    )


_MFA_FAILS: dict[str, list[float]] = {}
MFA_MAX_FAILS = 5
MFA_FAIL_WINDOW = 15 * 60


@router.post("/login/mfa", response_model=TokenResponse)
async def login_mfa(body: MfaLoginRequest, db: AsyncSession = Depends(get_db)):
    payload = decode_token(body.mfa_token)
    if not payload or payload.get("type") != "mfa_pending":
        raise Unauthorized("Your login expired. Please enter your password again.")
    user_id = payload.get("sub")
    now = time.time()
    fails = [t for t in _MFA_FAILS.get(user_id, []) if now - t < MFA_FAIL_WINDOW]
    if len(fails) >= MFA_MAX_FAILS:
        raise Unauthorized("Too many wrong codes. Please wait 15 minutes and try again.")
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user or not user.is_active or not user.totp_enabled_at:
        raise Unauthorized("Invalid login")
    secret = totp.decrypt(user.totp_secret_enc or "")
    if not secret or not totp.verify(secret, body.code):
        _MFA_FAILS[user_id] = fails + [now]
        raise Unauthorized("Wrong code. Use the current 6-digit code from your authenticator app.")
    _MFA_FAILS.pop(user_id, None)
    return TokenResponse(
        access_token=create_access_token(str(user.id), extra={"mfa": True}),
        refresh_token=create_refresh_token(str(user.id), extra={"mfa": True}),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    payload = decode_token(body.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise Unauthorized("Invalid refresh token")

    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise Unauthorized("User not found or inactive")

    if not session_is_current(payload, user.password_changed_at):
        raise Unauthorized("Your password was changed. Please log in again.")

    extra = {"mfa": True} if payload.get("mfa") else None
    return TokenResponse(
        access_token=create_access_token(str(user.id), extra=extra),
        refresh_token=create_refresh_token(str(user.id), extra=extra),
    )


@router.get("/me", response_model=UserResponse)
async def get_me(user: User = Depends(get_current_user)):
    return UserResponse(
        id=str(user.id),
        email=user.email,
        role=user.role.value,
        is_active=user.is_active,
        email_verified_at=user.email_verified_at.isoformat() if user.email_verified_at else None,
    )


@router.post("/email/verify")
async def verify_email(
    token: str,
    db: AsyncSession = Depends(get_db),
):
    payload = decode_token(token)
    if not payload or payload.get("type") != "email_verify":
        raise ValidationError("Invalid or expired verification link")

    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise ValidationError("User not found")

    if user.email_verified_at:
        return {"message": "Email already verified"}

    user.email_verified_at = datetime.now(timezone.utc)
    await db.flush()
    return {"message": "Email verified successfully"}


@router.post("/email/resend")
async def resend_verification(
    background: BackgroundTasks,
    user: User = Depends(get_current_user),
):
    if user.email_verified_at:
        return {"message": "Email already verified"}

    verify_token = create_access_token(str(user.id), token_type="email_verify", ttl_hours=24)
    background.add_task(send_verification_email, user.email, verify_token)
    return {"message": "Verification email sent"}


# --- Forgot / change password ---

RESET_SENT = {"message": "If this email exists, we sent a link."}


@router.post("/password/forgot")
async def forgot_password(
    body: PasswordResetRequest,
    request: Request,
    background: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Always the same answer, so nobody can find out which emails have an account."""
    if not allow(f"forgot-ip:{audit.client_ip(request)}", 10, 60 * 60):
        raise RateLimited()
    if not allow(f"forgot-email:{body.email.lower()}", 3, 60 * 60):
        return RESET_SENT
    result = await db.execute(select(User).where(
        func.lower(User.email) == body.email.lower(),
        # No password yet = a prepared page that must be claimed with its own link.
        User.password_hash.is_not(None),
        User.is_active.is_(True),
        # The admin password is set on the server (ADMIN_PASSWORD).
        User.role != UserRole.admin,
    ))
    for user in result.scalars().all():
        token, _ = await one_time_tokens.issue(db, user.id, one_time_tokens.PASSWORD_RESET)
        background.add_task(send_password_reset_email, user.email, token)
    return RESET_SENT


@router.post("/password/reset")
async def reset_password(
    body: PasswordResetConfirm,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    if not allow(f"reset:{audit.client_ip(request)}", 10, 15 * 60):
        raise RateLimited()
    row = await one_time_tokens.find(db, body.token, one_time_tokens.PASSWORD_RESET, lock=True)
    user = await db.get(User, row.user_id) if one_time_tokens.is_live(row) else None
    if not user or not user.is_active:
        raise ValidationError("This link has expired or was already used. Please request a new one.")
    now = datetime.now(timezone.utc)
    row.used_at = now
    user.password_hash = hash_password(body.new_password)
    user.password_changed_at = now  # signs out every existing session
    await audit.record(db, request, user.id, "user.password.reset", "user", user.id)
    await db.flush()
    return {"message": "Password updated. You can log in now."}


@router.post("/password/change", response_model=TokenResponse)
async def change_password(
    body: PasswordChangeRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if user.role == UserRole.admin:
        raise Forbidden("The admin password is set on the server.")
    if not allow(f"change:{user.id}", 10, 15 * 60):
        raise RateLimited()
    if not user.password_hash or not verify_password(body.current_password, user.password_hash):
        raise ValidationError("Your current password is not correct.")
    user.password_hash = hash_password(body.new_password)
    user.password_changed_at = datetime.now(timezone.utc)  # signs out other devices
    await one_time_tokens.revoke_all(db, user.id, one_time_tokens.PASSWORD_RESET)
    await audit.record(db, request, user.id, "user.password.change", "user", user.id)
    await db.flush()
    # New tokens keep this browser signed in.
    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id)),
    )
