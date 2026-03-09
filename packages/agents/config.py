"""Agent configuration and model settings."""

from __future__ import annotations

import os
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class ModelId(StrEnum):
    """Available Claude model identifiers."""

    OPUS = "claude-opus-4-6"
    SONNET = "claude-sonnet-4-6"
    HAIKU = "claude-haiku-4-5"


class AutonomyLevel(StrEnum):
    """How much freedom agents have to act without human approval."""

    LOW = "low"        # All actions require human approval
    MEDIUM = "medium"  # Low-risk auto-approved, medium+ needs approval
    HIGH = "high"      # Low and medium auto-approved, only high-risk needs approval


class GuardrailThresholds(BaseModel):
    """Default thresholds for guardrail systems."""

    max_price_change_pct: float = Field(default=15.0, description="Max % price change before HIGH risk")
    medium_price_change_pct: float = Field(default=5.0, description="% price change threshold for MEDIUM risk")
    max_bulk_products: int = Field(default=10, description="Product count threshold for HIGH risk")
    circuit_breaker_failure_threshold: int = Field(default=3, description="Consecutive failures to trip breaker")
    circuit_breaker_recovery_seconds: float = Field(default=300.0, description="Seconds before half-open attempt")
    rate_limit_actions_per_hour: int = Field(default=50, description="Default actions/hour per agent")
    rate_limit_burst: int = Field(default=10, description="Burst capacity for token bucket")


class ScheduleConfig(BaseModel):
    """Scheduling intervals for recurring agent tasks."""

    pricing_sync_minutes: int = Field(default=30)
    inventory_sync_minutes: int = Field(default=15)
    analytics_rollup_minutes: int = Field(default=60)
    anomaly_check_minutes: int = Field(default=10)


class AgentModelAssignments(BaseModel):
    """Which model each agent type uses."""

    supervisor: ModelId = ModelId.OPUS
    pricing: ModelId = ModelId.SONNET
    inventory: ModelId = ModelId.SONNET
    analytics: ModelId = ModelId.HAIKU
    safety: ModelId = ModelId.OPUS


class AgentConfig(BaseModel):
    """Top-level agent system configuration."""

    anthropic_api_key: str = Field(default="")
    anthropic_api_base: str = Field(default="https://api.anthropic.com")
    model_assignments: AgentModelAssignments = Field(default_factory=AgentModelAssignments)
    guardrails: GuardrailThresholds = Field(default_factory=GuardrailThresholds)
    schedule: ScheduleConfig = Field(default_factory=ScheduleConfig)
    autonomy_level: AutonomyLevel = Field(default=AutonomyLevel.MEDIUM)
    redis_url: str = Field(default="redis://localhost:6379/0")
    database_url: str = Field(default="postgresql://localhost:5432/agentops")
    max_concurrent_agents: int = Field(default=5)
    request_timeout_seconds: float = Field(default=30.0)

    @classmethod
    def from_env(cls) -> AgentConfig:
        """Load configuration from environment variables."""
        return cls(
            anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
            anthropic_api_base=os.environ.get("ANTHROPIC_API_BASE", "https://api.anthropic.com"),
            redis_url=os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
            database_url=os.environ.get("DATABASE_URL", "postgresql://localhost:5432/agentops"),
            autonomy_level=AutonomyLevel(
                os.environ.get("AGENT_AUTONOMY_LEVEL", "medium")
            ),
            max_concurrent_agents=int(
                os.environ.get("MAX_CONCURRENT_AGENTS", "5")
            ),
            request_timeout_seconds=float(
                os.environ.get("REQUEST_TIMEOUT_SECONDS", "30.0")
            ),
        )


def get_default_config() -> AgentConfig:
    """Return default configuration, preferring env vars when available."""
    try:
        return AgentConfig.from_env()
    except Exception:
        return AgentConfig()
