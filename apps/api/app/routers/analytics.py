"""Analytics routes."""

from fastapi import APIRouter, Query

from app.dependencies import CurrentUser, DBSession
from app.schemas.analytics import (
    AgentROIResponse,
    ChannelBreakdown,
    ConversionData,
    PnLResponse,
)
from app.services import analytics_service

router = APIRouter()


@router.get("/pnl", response_model=list[PnLResponse])
async def get_pnl(
    user: CurrentUser,
    db: DBSession,
    days: int = Query(default=30, ge=7, le=365),
):
    return await analytics_service.get_pnl(db, user.merchant_id, days)


@router.get("/by-channel", response_model=list[ChannelBreakdown])
async def get_by_channel(user: CurrentUser, db: DBSession):
    return await analytics_service.get_by_channel(db, user.merchant_id)


@router.get("/agent-roi", response_model=list[AgentROIResponse])
async def get_agent_roi(user: CurrentUser, db: DBSession):
    return await analytics_service.get_agent_roi(db, user.merchant_id)


@router.get("/conversion", response_model=list[ConversionData])
async def get_conversion(user: CurrentUser, db: DBSession):
    return await analytics_service.get_conversion_data(db, user.merchant_id)
