"""Authentication service - user registration, login, token management."""

from fastapi import HTTPException, status
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.merchant import Merchant, PlanType
from app.models.user import User, UserRole
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.utils.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


async def register_merchant_and_user(db: AsyncSession, data: RegisterRequest) -> TokenResponse:
    # Check if email already exists
    existing = await db.execute(select(User).where(User.email == data.email))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists.",
        )

    # Create merchant
    merchant = Merchant(
        name=data.merchant_name,
        email=data.email,
        plan=PlanType.FREE,
    )
    db.add(merchant)
    await db.flush()

    # Create owner user
    user = User(
        merchant_id=merchant.id,
        email=data.email,
        hashed_password=hash_password(data.password),
        name=data.name,
        role=UserRole.OWNER,
    )
    db.add(user)
    await db.flush()

    access_token = create_access_token(user.id, merchant.id)
    refresh_token = create_refresh_token(user.id, merchant.id)

    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


async def login_user(db: AsyncSession, data: LoginRequest) -> TokenResponse:
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    access_token = create_access_token(user.id, user.merchant_id)
    refresh_token = create_refresh_token(user.id, user.merchant_id)

    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


async def refresh_tokens(db: AsyncSession, refresh_token: str) -> TokenResponse:
    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type.",
            )
        user_id = int(payload["sub"])
        merchant_id = payload["merchant_id"]
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )

    # Verify merchant_id from token matches the user's actual merchant
    if user.merchant_id != merchant_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token merchant mismatch.",
        )

    new_access = create_access_token(user.id, user.merchant_id)
    new_refresh = create_refresh_token(user.id, user.merchant_id)

    return TokenResponse(access_token=new_access, refresh_token=new_refresh)
