"""Settings routes - integrations and autonomy controls."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import CurrentUser, DBSession
from app.models.agent_config import AgentConfig, AutonomyLevel
from app.models.integration import Integration
from app.schemas.analytics import (
    AutonomySettingsResponse,
    AutonomyUpdateRequest,
    IntegrationResponse,
    IntegrationUpdateRequest,
)

router = APIRouter()


@router.get("/integrations", response_model=list[IntegrationResponse])
async def get_integrations(user: CurrentUser, db: DBSession):
    result = await db.execute(
        select(Integration).where(Integration.merchant_id == user.merchant_id)
    )
    integrations = result.scalars().all()
    return [
        IntegrationResponse(
            id=i.id,
            provider=i.provider.value,
            status=i.status.value,
            last_sync=i.last_sync.isoformat() if i.last_sync else None,
            config_json=i.config_json,
        )
        for i in integrations
    ]


@router.put("/integrations/{integration_id}", response_model=IntegrationResponse)
async def update_integration(
    integration_id: int,
    data: IntegrationUpdateRequest,
    user: CurrentUser,
    db: DBSession,
):
    result = await db.execute(
        select(Integration).where(
            and_(
                Integration.id == integration_id,
                Integration.merchant_id == user.merchant_id,
            )
        )
    )
    integration = result.scalar_one_or_none()
    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Integration not found."
        )

    if data.status is not None:
        from app.models.integration import IntegrationStatus

        try:
            integration.status = IntegrationStatus(data.status)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status: {data.status}",
            )
    if data.config_json is not None:
        integration.config_json = data.config_json

    await db.flush()
    return IntegrationResponse(
        id=integration.id,
        provider=integration.provider.value,
        status=integration.status.value,
        last_sync=integration.last_sync.isoformat() if integration.last_sync else None,
        config_json=integration.config_json,
    )


@router.get("/autonomy", response_model=AutonomySettingsResponse)
async def get_autonomy(user: CurrentUser, db: DBSession):
    result = await db.execute(
        select(AgentConfig).where(AgentConfig.merchant_id == user.merchant_id)
    )
    configs = result.scalars().all()
    agents = [
        {
            "agent_type": c.agent_type.value,
            "enabled": c.enabled,
            "autonomy_level": c.autonomy_level.value,
            "max_price_change_pct": c.max_price_change_pct,
            "max_daily_actions": c.max_daily_actions,
        }
        for c in configs
    ]
    return AutonomySettingsResponse(agents=agents)


@router.put("/autonomy", response_model=AutonomySettingsResponse)
async def update_autonomy(data: AutonomyUpdateRequest, user: CurrentUser, db: DBSession):
    from app.models.agent_action import AgentType

    try:
        at = AgentType(data.agent_type)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid agent type: {data.agent_type}",
        )

    result = await db.execute(
        select(AgentConfig).where(
            and_(
                AgentConfig.merchant_id == user.merchant_id,
                AgentConfig.agent_type == at,
            )
        )
    )
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Agent config not found."
        )

    try:
        config.autonomy_level = AutonomyLevel(data.autonomy_level)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid autonomy level: {data.autonomy_level}",
        )

    if data.max_price_change_pct is not None:
        config.max_price_change_pct = data.max_price_change_pct
    if data.max_daily_actions is not None:
        config.max_daily_actions = data.max_daily_actions

    await db.flush()

    # Return full list
    all_result = await db.execute(
        select(AgentConfig).where(AgentConfig.merchant_id == user.merchant_id)
    )
    configs = all_result.scalars().all()
    agents = [
        {
            "agent_type": c.agent_type.value,
            "enabled": c.enabled,
            "autonomy_level": c.autonomy_level.value,
            "max_price_change_pct": c.max_price_change_pct,
            "max_daily_actions": c.max_daily_actions,
        }
        for c in configs
    ]
    return AutonomySettingsResponse(agents=agents)
