"""
FastAPI dependencies for authentication.
Use get_current_brand as Depends() on all protected routes.
"""

from fastapi import Depends, HTTPException, Header
import jwt

from service.auth.utils import decode_token


async def get_current_brand(authorization: str = Header(...)) -> str:
    """
    Extract brand_id from Bearer JWT token.
    Returns brand_id as string (UUID).
    Raises 401 if token is missing, invalid, or expired.
    """
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = parts[1]
    try:
        payload = decode_token(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type")

    brand_id = payload.get("brand_id")
    if not brand_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    return brand_id
