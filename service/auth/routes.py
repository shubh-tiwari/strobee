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
)
from service.auth.utils import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)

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
