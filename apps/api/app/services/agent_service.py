"""Agent management service - action logging, config management, cycle execution."""

from datetime import UTC, datetime
from typing import Any

import structlog
from fastapi import HTTPException, status
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent_action import ActionStatus, AgentAction, AgentType
from app.models.agent_config import AgentConfig
from app.schemas.agent import (
    AgentActionResponse,
    AgentConfigResponse,
    AgentConfigUpdateRequest,
    AgentRunResponse,
    AgentSummary,
)

logger = structlog.get_logger()


def _validate_agent_type(agent_type: str) -> AgentType:
    try:
        return AgentType(agent_type)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Invalid agent type: {agent_type}. "
                f"Must be one of: {[t.value for t in AgentType]}"
            ),
        )


async def list_agents(db: AsyncSession, merchant_id: int) -> list[AgentSummary]:
    configs_result = await db.execute(
        select(AgentConfig).where(AgentConfig.merchant_id == merchant_id)
    )
    configs = configs_result.scalars().all()

    summaries = []
    today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)

    for config in configs:
        # Actions today
        today_count_result = await db.execute(
            select(func.count(AgentAction.id)).where(
                and_(
                    AgentAction.merchant_id == merchant_id,
                    AgentAction.agent_type == config.agent_type,
                    AgentAction.created_at >= today_start,
                )
            )
        )
        actions_today = today_count_result.scalar() or 0

        # Pending actions
        pending_result = await db.execute(
            select(func.count(AgentAction.id)).where(
                and_(
                    AgentAction.merchant_id == merchant_id,
                    AgentAction.agent_type == config.agent_type,
                    AgentAction.status == ActionStatus.PROPOSED,
                )
            )
        )
        actions_pending = pending_result.scalar() or 0

        # Last action
        last_action_result = await db.execute(
            select(AgentAction.created_at)
            .where(
                and_(
                    AgentAction.merchant_id == merchant_id,
                    AgentAction.agent_type == config.agent_type,
                )
            )
            .order_by(AgentAction.created_at.desc())
            .limit(1)
        )
        last_action_at = last_action_result.scalar_one_or_none()

        summaries.append(
            AgentSummary(
                agent_type=config.agent_type.value,
                enabled=config.enabled,
                autonomy_level=config.autonomy_level.value,
                actions_today=actions_today,
                actions_pending=actions_pending,
                last_action_at=last_action_at,
            )
        )

    return summaries


async def get_agent_actions(
    db: AsyncSession, merchant_id: int, agent_type: str, page: int = 1, page_size: int = 20
) -> tuple[list[AgentActionResponse], int]:
    at = _validate_agent_type(agent_type)

    count_result = await db.execute(
        select(func.count(AgentAction.id)).where(
            and_(
                AgentAction.merchant_id == merchant_id,
                AgentAction.agent_type == at,
            )
        )
    )
    total = count_result.scalar() or 0

    result = await db.execute(
        select(AgentAction)
        .where(
            and_(
                AgentAction.merchant_id == merchant_id,
                AgentAction.agent_type == at,
            )
        )
        .order_by(AgentAction.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    actions = [AgentActionResponse.model_validate(a) for a in result.scalars().all()]

    return actions, total


async def toggle_agent(
    db: AsyncSession, merchant_id: int, agent_type: str, enabled: bool
) -> AgentConfigResponse:
    at = _validate_agent_type(agent_type)

    result = await db.execute(
        select(AgentConfig).where(
            and_(
                AgentConfig.merchant_id == merchant_id,
                AgentConfig.agent_type == at,
            )
        )
    )
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent config not found.")

    config.enabled = enabled
    await db.flush()
    return AgentConfigResponse.model_validate(config)


async def update_agent_config(
    db: AsyncSession, merchant_id: int, agent_type: str, data: AgentConfigUpdateRequest
) -> AgentConfigResponse:
    at = _validate_agent_type(agent_type)

    result = await db.execute(
        select(AgentConfig).where(
            and_(
                AgentConfig.merchant_id == merchant_id,
                AgentConfig.agent_type == at,
            )
        )
    )
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent config not found.")

    if data.autonomy_level is not None:
        from app.models.agent_config import AutonomyLevel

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
    if data.config_json is not None:
        config.config_json = data.config_json

    await db.flush()
    return AgentConfigResponse.model_validate(config)


async def approve_action(
    db: AsyncSession, merchant_id: int, agent_type: str, action_id: int
) -> AgentActionResponse:
    _validate_agent_type(agent_type)

    result = await db.execute(
        select(AgentAction).where(
            and_(
                AgentAction.id == action_id,
                AgentAction.merchant_id == merchant_id,
            )
        )
    )
    action = result.scalar_one_or_none()
    if not action:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action not found.")

    if action.status != ActionStatus.PROPOSED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Action is already {action.status.value}.",
        )

    action.status = ActionStatus.APPROVED
    await db.flush()
    return AgentActionResponse.model_validate(action)


async def run_agent_cycle(
    db: AsyncSession,
    merchant_id: int,
    task_type: str = "full_cycle",
    payload: dict[str, Any] | None = None,
) -> AgentRunResponse:
    """Kick off an agent cycle via the worker and return the result."""
    valid_types = {"full_cycle", "pricing", "inventory", "analytics"}
    if task_type not in valid_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid task_type: {task_type}. Must be one of: {sorted(valid_types)}",
        )

    # Check that the relevant agent(s) are enabled
    if task_type != "full_cycle":
        at = _validate_agent_type(task_type)
        cfg_result = await db.execute(
            select(AgentConfig).where(
                and_(
                    AgentConfig.merchant_id == merchant_id,
                    AgentConfig.agent_type == at,
                )
            )
        )
        cfg = cfg_result.scalar_one_or_none()
        if cfg and not cfg.enabled:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Agent '{task_type}' is disabled for this merchant.",
            )

    log = logger.bind(merchant_id=merchant_id, task_type=task_type)
    log.info("agent_cycle_api_triggered")

    try:
        from packages.agents.worker import run_cycle

        result = await run_cycle(
            db=db,
            merchant_id=merchant_id,
            task_type=task_type,
            payload=payload,
        )

        return AgentRunResponse(
            task_id=result.task_id,
            agent_name=result.agent_name,
            success=result.success,
            actions_proposed=result.actions_proposed,
            actions_executed=result.actions_executed,
            actions_rejected=result.actions_rejected,
            summary=result.summary,
            errors=result.errors,
            duration_ms=result.duration_ms,
        )
    except ImportError:
        log.warning("agent_worker_not_available")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Agent worker is not available. Ensure the agents package is installed.",
        )
    except Exception as exc:
        log.error("agent_cycle_api_failed", error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent cycle failed: {str(exc)}",
        )


async def reject_action(
    db: AsyncSession, merchant_id: int, agent_type: str, action_id: int
) -> AgentActionResponse:
    _validate_agent_type(agent_type)

    result = await db.execute(
        select(AgentAction).where(
            and_(
                AgentAction.id == action_id,
                AgentAction.merchant_id == merchant_id,
            )
        )
    )
    action = result.scalar_one_or_none()
    if not action:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action not found.")

    if action.status != ActionStatus.PROPOSED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Action is already {action.status.value}.",
        )

    action.status = ActionStatus.REJECTED
    await db.flush()
    return AgentActionResponse.model_validate(action)
