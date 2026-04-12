"""
Auth routes: signup, login, token refresh.
These are public (no auth required).
Includes rate limiting on login to prevent brute force attacks.
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
import jwt

from service.database import get_db
from service.cache import get_redis
from service.db.crud import get_brand_by_email, create_brand
from service.auth.schemas import (
    SignupRequest,
    LoginRequest,
    TokenResponse,
    RefreshRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    DeleteAccountRequest,
)
from service.auth.deps import get_current_brand
from service.auth.utils import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from service.db.crud import get_brand_by_id
from service.config import get_settings
from service.email.client import send_email

router = APIRouter()

# Rate limit: max login attempts per IP within window
MAX_LOGIN_ATTEMPTS = 10
LOGIN_WINDOW_SECONDS = 900  # 15 minutes


async def _check_login_rate(request: Request):
    """Rate limit login attempts by IP. 10 attempts per 15 minutes."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"login_attempts:{client_ip}"

    r = await get_redis()
    attempts = await r.get(key)

    if attempts and int(attempts) >= MAX_LOGIN_ATTEMPTS:
        raise HTTPException(
            status_code=429,
            detail="Too many login attempts. Try again in 15 minutes.",
        )

    pipe = r.pipeline()
    pipe.incr(key)
    pipe.expire(key, LOGIN_WINDOW_SECONDS)
    await pipe.execute()


@router.post("/signup", response_model=TokenResponse)
async def signup(req: SignupRequest, db: AsyncSession = Depends(get_db)):
    """Create a new brand account and return JWT tokens."""
    existing = await get_brand_by_email(db, req.email)
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    if len(req.password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 8 characters",
        )

    hashed = hash_password(req.password)
    brand = await create_brand(db, req.name, req.email, hashed)

    return TokenResponse(
        access_token=create_access_token(str(brand.id)),
        refresh_token=create_refresh_token(str(brand.id)),
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    req: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate and return JWT tokens. Rate limited to prevent brute force."""
    await _check_login_rate(request)

    brand = await get_brand_by_email(db, req.email)
    if not brand:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not verify_password(req.password, brand.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return TokenResponse(
        access_token=create_access_token(str(brand.id)),
        refresh_token=create_refresh_token(str(brand.id)),
    )


@router.post("/forgot-password")
async def forgot_password(
    req: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """Send a password reset link to the user's email."""
    brand = await get_brand_by_email(db, req.email)

    # Always return success (don't reveal if email exists)
    if not brand:
        return {"status": "ok", "message": "If this email is registered, you'll receive a reset link."}

    # Create a short-lived reset token (15 minutes)
    import datetime as dt
    settings = get_settings()
    reset_token = jwt.encode(
        {
            "brand_id": str(brand.id),
            "type": "reset",
            "exp": dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=15),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )

    # Send reset email
    reset_url = f"{settings.frontend_url}/reset-password?token={reset_token}"
    import asyncio
    asyncio.get_event_loop().run_in_executor(
        None,
        send_email,
        [req.email],
        "Strobdash — Reset Your Password",
        f"""
        <div style="font-family:sans-serif;max-width:480px;margin:0 auto;padding:40px 20px;">
            <h2 style="color:#1e293b;">Reset your password</h2>
            <p style="color:#64748b;line-height:1.6;">
                Click the button below to reset your Strobdash password.
                This link expires in 15 minutes.
            </p>
            <a href="{reset_url}"
               style="display:inline-block;background:#1e293b;color:white;padding:12px 24px;
                      border-radius:8px;text-decoration:none;font-weight:bold;margin:16px 0;">
                Reset Password
            </a>
            <p style="color:#94a3b8;font-size:12px;margin-top:24px;">
                If you didn't request this, ignore this email.
            </p>
        </div>
        """,
    )

    return {"status": "ok", "message": "If this email is registered, you'll receive a reset link."}


@router.post("/reset-password")
async def reset_password(
    req: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """Reset password using the token from the email link."""
    try:
        payload = decode_token(req.token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=400, detail="Reset link has expired. Request a new one.")
    except jwt.PyJWTError:
        raise HTTPException(status_code=400, detail="Invalid reset link.")

    if payload.get("type") != "reset":
        raise HTTPException(status_code=400, detail="Invalid reset token.")

    if len(req.new_password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters.")

    brand_id = payload.get("brand_id")
    brand = await get_brand_by_id(db, brand_id)
    if not brand:
        raise HTTPException(status_code=400, detail="Account not found.")

    brand.password_hash = hash_password(req.new_password)
    await db.commit()

    return {"status": "ok", "message": "Password reset successfully. You can now login."}


@router.post("/refresh", response_model=TokenResponse)
async def refresh(req: RefreshRequest):
    """Exchange a refresh token for a new access token."""
    try:
        payload = decode_token(req.refresh_token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Refresh token expired — please login again")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type")

    brand_id = payload.get("brand_id")
    return TokenResponse(
        access_token=create_access_token(brand_id),
        refresh_token=create_refresh_token(brand_id),
    )


@router.post("/delete-account")
async def delete_account(
    req: DeleteAccountRequest,
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """
    Permanently delete account and all data.
    Requires: current password + typing "DELETE MY ACCOUNT".
    CASCADE deletes: integrations, conversations, snapshots, csv_uploads, weekly_reports.
    """
    if req.confirmation != "DELETE MY ACCOUNT":
        raise HTTPException(
            status_code=400,
            detail='Type "DELETE MY ACCOUNT" to confirm.',
        )

    brand = await get_brand_by_id(db, brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Account not found")

    if not verify_password(req.password, brand.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect password")

    # Use raw SQL delete — PostgreSQL CASCADE handles related tables
    import uuid
    from sqlalchemy import text
    await db.execute(text("DELETE FROM brands WHERE id = :id"), {"id": uuid.UUID(brand_id)})
    await db.commit()

    return {"status": "ok", "message": "Account and all data permanently deleted."}
