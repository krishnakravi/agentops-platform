"""Abstract base class for all agents in the orchestration system."""

from __future__ import annotations

import time
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any

import httpx
import structlog
from pydantic import BaseModel, Field

from .config import AgentConfig, ModelId

logger = structlog.get_logger()


class AgentType(StrEnum):
    """Classification of agent specialisation."""

    SUPERVISOR = "supervisor"
    PRICING = "pricing"
    INVENTORY = "inventory"
    ANALYTICS = "analytics"
    SAFETY = "safety"


class AgentStatus(StrEnum):
    """Runtime status of an agent instance."""

    ACTIVE = "active"
    IDLE = "idle"
    PAUSED = "paused"
    ERROR = "error"


class RiskLevel(StrEnum):
    """Risk classification for a proposed action."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class AgentContext(BaseModel):
    """Runtime context passed into an agent run."""

    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    merchant_id: str = ""
    trigger: str = "manual"  # manual | scheduled | webhook
    payload: dict[str, Any] = Field(default_factory=dict)
    parent_task_id: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ProposedAction(BaseModel):
    """An action an agent wants to take, subject to safety review."""

    action_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    agent_name: str
    agent_type: AgentType
    action_type: str  # e.g. "price_change", "inventory_sync", "reorder_alert"
    description: str
    risk_level: RiskLevel = RiskLevel.LOW
    parameters: dict[str, Any] = Field(default_factory=dict)
    reasoning: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ActionResult(BaseModel):
    """Outcome of executing or reviewing a proposed action."""

    action_id: str
    approved: bool
    executed: bool = False
    result: dict[str, Any] = Field(default_factory=dict)
    rejection_reason: str = ""
    reviewed_by: str = ""
    executed_at: datetime | None = None


class AgentAction(BaseModel):
    """Historical record of an action taken by an agent."""

    action_id: str
    agent_name: str
    agent_type: AgentType
    action_type: str
    description: str
    risk_level: RiskLevel
    parameters: dict[str, Any] = Field(default_factory=dict)
    result: dict[str, Any] = Field(default_factory=dict)
    success: bool
    created_at: datetime
    duration_ms: float = 0.0


class AgentResult(BaseModel):
    """Result returned from an agent run."""

    task_id: str
    agent_name: str
    success: bool
    actions_proposed: int = 0
    actions_executed: int = 0
    actions_rejected: int = 0
    summary: str = ""
    data: dict[str, Any] = Field(default_factory=dict)
    errors: list[str] = Field(default_factory=list)
    duration_ms: float = 0.0


class BaseAgent(ABC):
    """Abstract base class all agents inherit from."""

    name: str
    agent_type: AgentType
    model: ModelId

    def __init__(self, config: AgentConfig) -> None:
        self.config = config
        self._status: AgentStatus = AgentStatus.IDLE
        self._action_history: list[AgentAction] = []
        self._http_client: httpx.AsyncClient | None = None
        self._log = logger.bind(agent=self.name, agent_type=self.agent_type)

    @property
    def status(self) -> AgentStatus:
        return self._status

    @status.setter
    def status(self, value: AgentStatus) -> None:
        old = self._status
        self._status = value
        self._log.info("status_changed", old_status=old, new_status=value)

    async def _get_http_client(self) -> httpx.AsyncClient:
        """Lazy-initialise and return the shared HTTP client."""
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.AsyncClient(
                base_url=self.config.anthropic_api_base,
                headers={
                    "x-api-key": self.config.anthropic_api_key,
                    "anthropic-version": "2024-01-01",
                    "content-type": "application/json",
                },
                timeout=httpx.Timeout(self.config.request_timeout_seconds),
            )
        return self._http_client

    async def call_model(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 4096,
        temperature: float = 0.0,
    ) -> str:
        """Call the Claude API and return the assistant text response."""
        client = await self._get_http_client()
        payload = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_message}],
        }
        self._log.debug("model_call", model=self.model, tokens=max_tokens)
        response = await client.post("/v1/messages", json=payload)
        response.raise_for_status()
        data = response.json()
        # Extract text from the first content block
        content_blocks = data.get("content", [])
        text_parts = [b["text"] for b in content_blocks if b.get("type") == "text"]
        return "\n".join(text_parts)

    async def run(self, context: AgentContext) -> AgentResult:
        """Execute the agent's main logic with lifecycle hooks."""
        start = time.monotonic()
        self.status = AgentStatus.ACTIVE
        self._log.info("run_started", task_id=context.task_id, trigger=context.trigger)
        try:
            await self.on_start()
            result = await self._execute(context)
            result.duration_ms = (time.monotonic() - start) * 1000
            self.status = AgentStatus.IDLE
            self._log.info(
                "run_completed",
                task_id=context.task_id,
                success=result.success,
                duration_ms=result.duration_ms,
            )
            return result
        except Exception as exc:
            self.status = AgentStatus.ERROR
            await self.on_error(exc)
            self._log.error("run_failed", task_id=context.task_id, error=str(exc))
            return AgentResult(
                task_id=context.task_id,
                agent_name=self.name,
                success=False,
                errors=[str(exc)],
                duration_ms=(time.monotonic() - start) * 1000,
            )
        finally:
            await self.on_stop()

    @abstractmethod
    async def _execute(self, context: AgentContext) -> AgentResult:
        """Subclasses implement their core logic here."""
        ...

    async def propose_action(self, action: ProposedAction) -> ProposedAction:
        """Register a proposed action. Returns the action (caller must route to safety)."""
        self._log.info(
            "action_proposed",
            action_id=action.action_id,
            action_type=action.action_type,
            risk_level=action.risk_level,
        )
        return action

    def record_action(self, action: AgentAction) -> None:
        """Store a completed action in local history."""
        self._action_history.append(action)

    async def get_recent_actions(self, limit: int = 20) -> list[AgentAction]:
        """Return the most recent actions from local history."""
        return self._action_history[-limit:]

    # --- Lifecycle hooks ---

    async def on_start(self) -> None:
        """Called before the agent begins executing."""
        pass

    async def on_stop(self) -> None:
        """Called after the agent finishes (success or failure)."""
        pass

    async def on_error(self, error: Exception) -> None:
        """Called when the agent encounters an unhandled error."""
        self._log.error("agent_error", error=str(error), exc_info=True)

    async def close(self) -> None:
        """Clean up resources."""
        if self._http_client and not self._http_client.is_closed:
            await self._http_client.aclose()
