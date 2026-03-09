"""Inventory pipeline: Sync -> Analyse -> Allocate -> Execute.

Orchestrates cross-channel inventory synchronisation and optimal
allocation as a sequential pipeline.
"""

from __future__ import annotations

import time
from enum import StrEnum
from typing import Any

import structlog
from pydantic import BaseModel, Field

from ..base_agent import AgentContext, ProposedAction
from ..events.event_bus import EventBus
from ..guardrails.risk_assessor import RiskAssessor
from ..inventory_agent import InventoryAgent
from ..safety_agent import SafetyAgent
from ..tools.notification_tools import Notification, NotificationChannel, NotificationTools

logger = structlog.get_logger()


class InventoryStage(StrEnum):
    SYNC = "sync"
    ANALYSE = "analyse"
    ALLOCATE = "allocate"
    EXECUTE = "execute"
    COMPLETE = "complete"
    FAILED = "failed"


class InventoryPipelineResult(BaseModel):
    success: bool
    stage_reached: InventoryStage
    products_synced: int = 0
    allocations_proposed: int = 0
    allocations_executed: int = 0
    low_stock_alerts: int = 0
    duration_ms: float = 0.0
    errors: list[str] = Field(default_factory=list)
    details: dict[str, Any] = Field(default_factory=dict)


class InventoryPipeline:
    """Sync -> Analyse -> Allocate -> Execute inventory flow."""

    def __init__(
        self,
        inventory_agent: InventoryAgent,
        safety_agent: SafetyAgent,
        event_bus: EventBus,
        notification_tools: NotificationTools | None = None,
        risk_assessor: RiskAssessor | None = None,
    ) -> None:
        self._inventory = inventory_agent
        self._safety = safety_agent
        self._event_bus = event_bus
        self._notifications = notification_tools
        self._risk_assessor = risk_assessor or RiskAssessor()

    async def run(self, context: AgentContext) -> InventoryPipelineResult:
        start = time.monotonic()
        errors: list[str] = []

        # Stage 1: Sync - gather inventory from all channels
        logger.info("inventory_pipeline_sync", task_id=context.task_id)
        inventory_data = await self._inventory._gather_inventory(context)
        if not inventory_data:
            return InventoryPipelineResult(
                success=True,
                stage_reached=InventoryStage.SYNC,
                duration_ms=(time.monotonic() - start) * 1000,
                errors=["No inventory data available"],
            )

        # Stage 2: Analyse - get model recommendations
        logger.info("inventory_pipeline_analyse", items=len(inventory_data))
        analysis = await self._inventory._analyse_inventory(inventory_data, context)
        allocations = analysis.get("allocations", [])
        low_stock = analysis.get("low_stock_alerts", [])

        if not allocations and not low_stock:
            return InventoryPipelineResult(
                success=True,
                stage_reached=InventoryStage.ANALYSE,
                products_synced=len(inventory_data),
                duration_ms=(time.monotonic() - start) * 1000,
            )

        # Stage 3: Allocate - safety review
        logger.info(
            "inventory_pipeline_allocate",
            allocations=len(allocations),
            alerts=len(low_stock),
        )
        approved_allocations: list[dict[str, Any]] = []
        for alloc in allocations:
            action = ProposedAction(
                agent_name=self._inventory.name,
                agent_type=self._inventory.agent_type,
                action_type="inventory_reallocation",
                description=f"Reallocate {alloc.get('sku', 'unknown')}",
                parameters={
                    "product_id": alloc.get("product_id", ""),
                    "sku": alloc.get("sku", ""),
                    "total_stock": alloc.get("total_stock", 0),
                    "channel_allocations": alloc.get("channel_allocations", {}),
                    "product_count": 1,
                },
                reasoning=alloc.get("reasoning", ""),
            )
            self._risk_assessor.assess(action)
            review = await self._safety.review_action(action, context)
            if review.approved:
                approved_allocations.append(alloc)
            else:
                errors.append(f"Allocation rejected for {alloc.get('sku')}: {review.rejection_reason}")

        # Stage 4: Execute approved allocations and send alerts
        logger.info("inventory_pipeline_execute", approved=len(approved_allocations))
        executed = 0
        for alloc in approved_allocations:
            try:
                event = self._inventory.create_inventory_updated_event(
                    product_id=alloc.get("product_id", ""),
                    channel="multi",
                    old_qty=alloc.get("total_stock", 0),
                    new_qty=alloc.get("total_stock", 0),
                    merchant_id=context.merchant_id,
                )
                await self._event_bus.publish(event)
                executed += 1
            except Exception as exc:
                errors.append(f"Execution failed for {alloc.get('sku')}: {exc}")

        # Send low-stock notifications
        alert_count = 0
        for alert in low_stock:
            alert_event = self._inventory.create_low_stock_alert(
                sku=alert.get("sku", ""),
                days_remaining=alert.get("days_remaining", 0),
                merchant_id=context.merchant_id,
            )
            await self._event_bus.publish(alert_event)
            alert_count += 1

            if self._notifications:
                severity = "critical" if alert.get("days_remaining", 99) <= 3 else "warning"
                await self._notifications.send(
                    Notification(
                        merchant_id=context.merchant_id,
                        channel=NotificationChannel.IN_APP,
                        severity=severity,
                        title=f"Low Stock: {alert.get('sku', 'Unknown')}",
                        body=(
                            f"SKU {alert.get('sku')} has approximately "
                            f"{alert.get('days_remaining', 0):.0f} days of stock. "
                            f"Recommended reorder: {alert.get('recommended_reorder_qty', 0)} units."
                        ),
                    )
                )

        return InventoryPipelineResult(
            success=True,
            stage_reached=InventoryStage.COMPLETE,
            products_synced=len(inventory_data),
            allocations_proposed=len(allocations),
            allocations_executed=executed,
            low_stock_alerts=alert_count,
            duration_ms=(time.monotonic() - start) * 1000,
            errors=errors,
        )
