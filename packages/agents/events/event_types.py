"""Event type definitions for the agent event bus."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class EventType(StrEnum):
    """All event types in the system."""

    PRICE_CHANGED = "price_changed"
    INVENTORY_UPDATED = "inventory_updated"
    ALERT_CREATED = "alert_created"
    AGENT_STATUS_CHANGED = "agent_status_changed"
    ACTION_PROPOSED = "action_proposed"
    ACTION_APPROVED = "action_approved"
    ACTION_REJECTED = "action_rejected"
    ANOMALY_DETECTED = "anomaly_detected"


class AgentEvent(BaseModel):
    """Base class for all events flowing through the event bus."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: EventType
    source_agent: str
    merchant_id: str = ""
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)


class PriceChanged(AgentEvent):
    """Emitted when a product price is updated on any channel."""

    event_type: EventType = EventType.PRICE_CHANGED
    product_id: str = ""
    channel: str = ""
    old_price: float = 0.0
    new_price: float = 0.0
    currency: str = "USD"
    reason: str = ""


class InventoryUpdated(AgentEvent):
    """Emitted when inventory levels change."""

    event_type: EventType = EventType.INVENTORY_UPDATED
    product_id: str = ""
    channel: str = ""
    old_quantity: int = 0
    new_quantity: int = 0
    warehouse_id: str = ""


class AlertCreated(AgentEvent):
    """Emitted when any agent raises an alert."""

    event_type: EventType = EventType.ALERT_CREATED
    severity: str = "info"  # info | warning | critical
    title: str = ""
    body: str = ""
    action_required: bool = False


class AgentStatusChanged(AgentEvent):
    """Emitted when an agent's runtime status changes."""

    event_type: EventType = EventType.AGENT_STATUS_CHANGED
    agent_name: str = ""
    old_status: str = ""
    new_status: str = ""


class ActionProposed(AgentEvent):
    """Emitted when an agent proposes an action for review."""

    event_type: EventType = EventType.ACTION_PROPOSED
    action_id: str = ""
    action_type: str = ""
    risk_level: str = "low"
    description: str = ""


class ActionApproved(AgentEvent):
    """Emitted when a proposed action is approved."""

    event_type: EventType = EventType.ACTION_APPROVED
    action_id: str = ""
    reviewed_by: str = ""
    auto_approved: bool = False


class ActionRejected(AgentEvent):
    """Emitted when a proposed action is rejected."""

    event_type: EventType = EventType.ACTION_REJECTED
    action_id: str = ""
    reviewed_by: str = ""
    reason: str = ""


class AnomalyDetected(AgentEvent):
    """Emitted when an anomaly is detected in sales or operational data."""

    event_type: EventType = EventType.ANOMALY_DETECTED
    anomaly_type: str = ""
    severity: str = "warning"
    affected_products: list[str] = Field(default_factory=list)
    description: str = ""
    data_points: dict[str, Any] = Field(default_factory=dict)
