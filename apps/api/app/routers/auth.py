"""Authentication routes."""

from fastapi import APIRouter

from app.dependencies import CurrentUser, DBSession
from app.schemas.auth import (
    LoginRequest,
    MeResponse,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services import auth_service

router = APIRouter()


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(data: RegisterRequest, db: DBSession):
    return await auth_service.register_merchant_and_user(db, data)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: DBSession):
    return await auth_service.login_user(db, data)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshRequest, db: DBSession):
    return await auth_service.refresh_tokens(db, data.refresh_token)


@router.get("/me", response_model=MeResponse)
async def me(user: CurrentUser, db: DBSession):
    from sqlalchemy import select

    from app.models.merchant import Merchant

    result = await db.execute(select(Merchant).where(Merchant.id == user.merchant_id))
    merchant = result.scalar_one()

    return MeResponse(
        user=UserResponse.model_validate(user),
        merchant_name=merchant.name,
        merchant_plan=merchant.plan.value,
    )
