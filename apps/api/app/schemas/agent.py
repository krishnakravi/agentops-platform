"""Agent action and configuration schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class AgentActionResponse(BaseModel):
    id: int
    merchant_id: int
    agent_type: str
    action_type: str
    description: str
    risk_level: str
    status: str
    metadata_json: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class AgentConfigResponse(BaseModel):
    id: int
    merchant_id: int
    agent_type: str
    enabled: bool
    autonomy_level: str
    max_price_change_pct: float
    max_daily_actions: int
    config_json: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AgentSummary(BaseModel):
    agent_type: str
    enabled: bool
    autonomy_level: str
    actions_today: int
    actions_pending: int
    last_action_at: datetime | None


class AgentConfigUpdateRequest(BaseModel):
    autonomy_level: str | None = None
    max_price_change_pct: float | None = Field(default=None, gt=0, le=50)
    max_daily_actions: int | None = Field(default=None, gt=0, le=1000)
    config_json: str | None = None


class AgentToggleRequest(BaseModel):
    enabled: bool


class AgentRunRequest(BaseModel):
    task_type: str = Field(
        default="full_cycle",
        description="One of: full_cycle, pricing, inventory, analytics",
    )
    payload: dict | None = Field(default=None, description="Additional context for the agent")


class AgentRunResponse(BaseModel):
    task_id: str
    agent_name: str
    success: bool
    actions_proposed: int = 0
    actions_executed: int = 0
    actions_rejected: int = 0
    summary: str = ""
    errors: list[str] = []
    duration_ms: float | None = None
