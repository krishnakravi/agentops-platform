"""Cross-channel inventory management agent.

Syncs stock levels, analyses sales velocity, proposes inventory
allocation across channels, and detects low-stock conditions.
"""

from __future__ import annotations

import json
from typing import Any

import structlog

from .base_agent import (
    AgentContext,
    AgentResult,
    AgentType,
    BaseAgent,
    ProposedAction,
)
from .config import AgentConfig, ModelId
from .events.event_types import AlertCreated, InventoryUpdated
from .guardrails.risk_assessor import RiskAssessor
from .tools.amazon_tools import AmazonTools
from .tools.shopify_tools import ShopifyTools

logger = structlog.get_logger()

INVENTORY_SYSTEM_PROMPT = """\
You are an inventory management agent for a multi-channel e-commerce business.
Analyse stock levels, sales velocity, and channel performance to recommend
optimal inventory allocation.

Rules:
- Prioritise channels with higher sales velocity and margins.
- Flag any SKU with fewer than 7 days of stock at current velocity.
- Never recommend allocating zero stock to any active channel.
- Output valid JSON only.

Respond with a JSON object:
{
  "allocations": [
    {
      "product_id": "...",
      "sku": "...",
      "total_stock": 0,
      "channel_allocations": {"shopify": 0, "amazon": 0},
      "reasoning": "..."
    }
  ],
  "low_stock_alerts": [
    {
      "product_id": "...",
      "sku": "...",
      "current_stock": 0,
      "daily_velocity": 0.0,
      "days_remaining": 0.0,
      "recommended_reorder_qty": 0
    }
  ]
}
"""


class InventoryAgent(BaseAgent):
    """Specialised agent for cross-channel inventory optimisation."""

    name = "inventory_agent"
    agent_type = AgentType.INVENTORY
    model = ModelId.SONNET

    def __init__(
        self,
        config: AgentConfig,
        shopify: ShopifyTools | None = None,
        amazon: AmazonTools | None = None,
        risk_assessor: RiskAssessor | None = None,
    ) -> None:
        super().__init__(config)
        self._shopify = shopify
        self._amazon = amazon
        self._risk_assessor = risk_assessor or RiskAssessor(config.guardrails)

    async def _execute(self, context: AgentContext) -> AgentResult:
        merchant_id = context.merchant_id

        # Step 1: Gather inventory from all channels
        inventory_data = await self._gather_inventory(context)
        if not inventory_data:
            return AgentResult(
                task_id=context.task_id,
                agent_name=self.name,
                success=True,
                summary="No inventory data available.",
            )

        # Step 2: Ask model for allocation recommendations
        analysis = await self._analyse_inventory(inventory_data, context)

        # Step 3: Create proposed actions
        proposed: list[ProposedAction] = []

        # Allocation proposals
        for alloc in analysis.get("allocations", []):
            action = ProposedAction(
                agent_name=self.name,
                agent_type=self.agent_type,
                action_type="inventory_reallocation",
                description=(
                    f"Reallocate {alloc['sku']}: "
                    f"{json.dumps(alloc['channel_allocations'])}"
                ),
                parameters={
                    "product_id": alloc["product_id"],
                    "sku": alloc["sku"],
                    "total_stock": alloc["total_stock"],
                    "channel_allocations": alloc["channel_allocations"],
                    "product_count": 1,
                },
                reasoning=alloc.get("reasoning", ""),
            )
            self._risk_assessor.assess(action)
            await self.propose_action(action)
            proposed.append(action)

        # Low-stock alert proposals
        for alert in analysis.get("low_stock_alerts", []):
            action = ProposedAction(
                agent_name=self.name,
                agent_type=self.agent_type,
                action_type="reorder_alert",
                description=(
                    f"Low stock alert: {alert['sku']} has "
                    f"{alert['days_remaining']:.0f} days remaining"
                ),
                parameters={
                    "product_id": alert["product_id"],
                    "sku": alert["sku"],
                    "current_stock": alert["current_stock"],
                    "daily_velocity": alert["daily_velocity"],
                    "days_remaining": alert["days_remaining"],
                    "recommended_reorder_qty": alert["recommended_reorder_qty"],
                },
                reasoning=f"Stock will run out in {alert['days_remaining']:.0f} days at current velocity.",
            )
            self._risk_assessor.assess(action)
            await self.propose_action(action)
            proposed.append(action)

        return AgentResult(
            task_id=context.task_id,
            agent_name=self.name,
            success=True,
            actions_proposed=len(proposed),
            summary=(
                f"Proposed {len(analysis.get('allocations', []))} allocations "
                f"and {len(analysis.get('low_stock_alerts', []))} reorder alerts."
            ),
            data={
                "analysis": analysis,
                "proposed_actions": [a.model_dump(mode="json") for a in proposed],
            },
        )

    async def _gather_inventory(
        self, context: AgentContext
    ) -> list[dict[str, Any]]:
        """Fetch inventory levels from all channels."""
        inventory: list[dict[str, Any]] = []
        location_id = context.payload.get("shopify_location_id", "")

        if self._shopify and location_id:
            try:
                levels = await self._shopify.get_inventory_levels(location_id)
                for lvl in levels:
                    inventory.append(
                        {
                            "channel": "shopify",
                            "inventory_item_id": str(lvl.get("inventory_item_id", "")),
                            "available": lvl.get("available", 0),
                            "location_id": location_id,
                        }
                    )
            except Exception as exc:
                self._log.warning("shopify_inventory_failed", error=str(exc))

        if self._amazon:
            try:
                summaries = await self._amazon.get_inventory_summaries()
                for s in summaries:
                    inventory.append(
                        {
                            "channel": "amazon",
                            "sku": s.get("sellerSku", ""),
                            "asin": s.get("asin", ""),
                            "available": s.get("totalQuantity", 0),
                            "fulfillable": s.get("fulfillableQuantity", 0),
                        }
                    )
            except Exception as exc:
                self._log.warning("amazon_inventory_failed", error=str(exc))

        return inventory

    async def _analyse_inventory(
        self,
        inventory_data: list[dict[str, Any]],
        context: AgentContext,
    ) -> dict[str, Any]:
        """Use the model to recommend inventory allocations."""
        user_msg = (
            "Here is the current inventory across channels:\n"
            f"```json\n{json.dumps(inventory_data, indent=2)}\n```\n\n"
            "Provide allocation recommendations and low-stock alerts."
        )
        try:
            raw = await self.call_model(
                system_prompt=INVENTORY_SYSTEM_PROMPT,
                user_message=user_msg,
                max_tokens=4096,
            )
            return json.loads(raw)
        except (json.JSONDecodeError, Exception) as exc:
            self._log.error("model_parse_error", error=str(exc))
            return {"allocations": [], "low_stock_alerts": []}

    def create_inventory_updated_event(
        self,
        product_id: str,
        channel: str,
        old_qty: int,
        new_qty: int,
        merchant_id: str,
    ) -> InventoryUpdated:
        return InventoryUpdated(
            source_agent=self.name,
            merchant_id=merchant_id,
            product_id=product_id,
            channel=channel,
            old_quantity=old_qty,
            new_quantity=new_qty,
        )

    def create_low_stock_alert(
        self, sku: str, days_remaining: float, merchant_id: str
    ) -> AlertCreated:
        return AlertCreated(
            source_agent=self.name,
            merchant_id=merchant_id,
            severity="warning" if days_remaining > 3 else "critical",
            title=f"Low Stock: {sku}",
            body=f"SKU {sku} has approximately {days_remaining:.0f} days of stock remaining.",
            action_required=True,
        )
