"""Shared type definitions used across the AgentOps Platform.

These types are the canonical definitions shared between the API,
agent system, and MCP integrations.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ─── Enums ─────────────────────────────────────────────────────────

class AgentType(str, Enum):
    SUPERVISOR = "supervisor"
    PRICING = "pricing"
    INVENTORY = "inventory"
    ANALYTICS = "analytics"
    SAFETY = "safety"


class AgentStatus(str, Enum):
    ACTIVE = "active"
    IDLE = "idle"
    PAUSED = "paused"
    ERROR = "error"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class AutonomyLevel(str, Enum):
    LOW = "low"        # All actions require human approval
    MEDIUM = "medium"  # Low-risk auto-approved, medium+ needs approval
    HIGH = "high"      # Only high-risk needs approval


class ActionStatus(str, Enum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    EXECUTED = "executed"
    REJECTED = "rejected"
    FAILED = "failed"


class ChannelType(str, Enum):
    SHOPIFY = "shopify"
    AMAZON = "amazon"
    EBAY = "ebay"
    STRIPE = "stripe"


class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AlertType(str, Enum):
    PRICE = "price"
    INVENTORY = "inventory"
    ANOMALY = "anomaly"
    SYSTEM = "system"
    AGENT = "agent"


# ─── Agent Models ──────────────────────────────────────────────────

class ProposedAction(BaseModel):
    """An action proposed by an agent, pending safety review."""
    agent_type: AgentType
    action_type: str
    description: str
    risk_level: RiskLevel = RiskLevel.LOW
    target_entity: str = ""       # e.g., product ID
    target_entity_name: str = ""  # e.g., "Wireless Earbuds Pro"
    parameters: dict[str, Any] = Field(default_factory=dict)
    reasoning: str = ""
    estimated_impact: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ActionResult(BaseModel):
    """Result after an action is executed or rejected."""
    action_id: str
    status: ActionStatus
    result_data: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    execution_ms: float = 0.0
    executed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AgentContext(BaseModel):
    """Context provided to an agent for a run cycle."""
    merchant_id: str
    agent_type: AgentType
    autonomy_level: AutonomyLevel = AutonomyLevel.MEDIUM
    config: dict[str, Any] = Field(default_factory=dict)
    trigger: str = "scheduled"  # scheduled, webhook, manual
    trigger_data: dict[str, Any] = Field(default_factory=dict)


class AgentResult(BaseModel):
    """Result from an agent run cycle."""
    agent_type: AgentType
    actions_proposed: int = 0
    actions_executed: int = 0
    actions_rejected: int = 0
    summary: str = ""
    duration_ms: float = 0.0
    errors: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


# ─── Event Models ──────────────────────────────────────────────────

class EventType(str, Enum):
    PRICE_CHANGED = "price_changed"
    INVENTORY_UPDATED = "inventory_updated"
    ALERT_CREATED = "alert_created"
    AGENT_STATUS_CHANGED = "agent_status_changed"
    ACTION_PROPOSED = "action_proposed"
    ACTION_APPROVED = "action_approved"
    ACTION_REJECTED = "action_rejected"
    ACTION_EXECUTED = "action_executed"
    ANOMALY_DETECTED = "anomaly_detected"
    SYSTEM_EVENT = "system_event"


class PlatformEvent(BaseModel):
    """Base event model for the event bus."""
    event_type: EventType
    merchant_id: str
    agent_type: AgentType | None = None
    data: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ─── Dashboard Models ──────────────────────────────────────────────

class KPIData(BaseModel):
    """Key Performance Indicator data for dashboard."""
    label: str
    value: float
    previous_value: float | None = None
    change_pct: float | None = None
    trend: str = "neutral"  # up, down, neutral
    format: str = "number"  # number, currency, percentage


class ChannelBreakdown(BaseModel):
    """Revenue/sales breakdown by channel."""
    channel: ChannelType
    revenue: float
    orders: int
    avg_order_value: float
    conversion_rate: float | None = None


# ─── Guardrail Models ─────────────────────────────────────────────

class GuardrailPolicy(BaseModel):
    """Policy definition for agent guardrails."""
    agent_type: AgentType
    max_price_change_pct: float = 15.0
    max_daily_actions: int = 100
    max_inventory_change_pct: float = 25.0
    require_safety_review: bool = True
    auto_approve_risk_levels: list[RiskLevel] = Field(default_factory=lambda: [RiskLevel.LOW])
    circuit_breaker_threshold: int = 3  # consecutive failures
    rate_limit_per_hour: int = 50


class CircuitBreakerState(BaseModel):
    """Circuit breaker state for an agent."""
    agent_type: AgentType
    is_open: bool = False
    failure_count: int = 0
    last_failure: datetime | None = None
    last_success: datetime | None = None
    half_open_at: datetime | None = None
