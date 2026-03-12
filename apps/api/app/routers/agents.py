"""Agent management routes."""

import math

from fastapi import APIRouter, Query

from app.dependencies import CurrentUser, DBSession
from app.schemas.agent import (
    AgentActionResponse,
    AgentConfigResponse,
    AgentConfigUpdateRequest,
    AgentRunRequest,
    AgentRunResponse,
    AgentSummary,
    AgentToggleRequest,
)
from app.schemas.common import PaginatedResponse
from app.services import agent_service

router = APIRouter()


@router.get("", response_model=list[AgentSummary])
async def list_agents(user: CurrentUser, db: DBSession):
    return await agent_service.list_agents(db, user.merchant_id)


@router.get("/{agent_type}/actions", response_model=PaginatedResponse[AgentActionResponse])
async def get_agent_actions(
    agent_type: str,
    user: CurrentUser,
    db: DBSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    actions, total = await agent_service.get_agent_actions(
        db, user.merchant_id, agent_type, page, page_size
    )
    return PaginatedResponse(
        items=actions,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if page_size > 0 else 0,
    )


@router.post("/{agent_type}/toggle", response_model=AgentConfigResponse)
async def toggle_agent(agent_type: str, data: AgentToggleRequest, user: CurrentUser, db: DBSession):
    return await agent_service.toggle_agent(db, user.merchant_id, agent_type, data.enabled)


@router.put("/{agent_type}/config", response_model=AgentConfigResponse)
async def update_agent_config(
    agent_type: str, data: AgentConfigUpdateRequest, user: CurrentUser, db: DBSession
):
    return await agent_service.update_agent_config(db, user.merchant_id, agent_type, data)


@router.post("/run", response_model=AgentRunResponse)
async def run_agent_cycle(body: AgentRunRequest, user: CurrentUser, db: DBSession):
    """Trigger an agent execution cycle (pricing, inventory, analytics, or full_cycle)."""
    return await agent_service.run_agent_cycle(
        db, user.merchant_id, body.task_type, body.payload
    )


@router.post("/{agent_type}/approve/{action_id}", response_model=AgentActionResponse)
async def approve_action(agent_type: str, action_id: int, user: CurrentUser, db: DBSession):
    return await agent_service.approve_action(db, user.merchant_id, agent_type, action_id)


@router.post("/{agent_type}/reject/{action_id}", response_model=AgentActionResponse)
async def reject_action(agent_type: str, action_id: int, user: CurrentUser, db: DBSession):
    return await agent_service.reject_action(db, user.merchant_id, agent_type, action_id)
