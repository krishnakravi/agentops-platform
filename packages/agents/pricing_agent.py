"""Autonomous pricing optimisation agent.

Fetches prices from all channels, analyses competitor data, calculates
optimal pricing considering margins/demand/competition, and proposes
price changes within guardrail bounds.
"""

from __future__ import annotations

import json
from typing import Any

import structlog

from .base_agent import (
    AgentAction,
    AgentContext,
    AgentResult,
    AgentType,
    BaseAgent,
    ProposedAction,
    RiskLevel,
)
from .config import AgentConfig, ModelId
from .events.event_types import PriceChanged
from .guardrails.risk_assessor import RiskAssessor
from .tools.amazon_tools import AmazonTools
from .tools.shopify_tools import ShopifyTools

logger = structlog.get_logger()

PRICING_SYSTEM_PROMPT = """\
You are a pricing optimisation agent for an e-commerce business.
Your job is to analyse current prices, competitor prices, sales velocity,
and margin data, then recommend optimal price adjustments.

Rules:
- Always provide reasoning for each recommendation.
- Consider margin floors: never recommend a price below cost + 10%.
- Factor in sales velocity: high-velocity items are price-sensitive.
- Be conservative: prefer small incremental changes.
- Output valid JSON only.

Respond with a JSON array of price recommendations:
[
  {
    "product_id": "...",
    "current_price": 0.0,
    "recommended_price": 0.0,
    "change_pct": 0.0,
    "reasoning": "..."
  }
]
"""


class PricingAgent(BaseAgent):
    """Specialised agent for cross-channel pricing optimisation."""

    name = "pricing_agent"
    agent_type = AgentType.PRICING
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
        self._log.info("pricing_run_start", merchant_id=merchant_id)

        # Step 1: Fetch current prices from all channels
        channel_prices = await self._fetch_channel_prices(context)
        if not channel_prices:
            return AgentResult(
                task_id=context.task_id,
                agent_name=self.name,
                success=True,
                summary="No products found to analyse.",
            )

        # Step 2: Fetch competitor pricing (Amazon)
        competitor_data = await self._fetch_competitor_data(context)

        # Step 3: Ask the model for recommendations
        recommendations = await self._get_recommendations(
            channel_prices, competitor_data, context
        )

        # Step 4: Create proposed actions for each recommendation
        proposed: list[ProposedAction] = []
        for rec in recommendations:
            change_pct = rec.get("change_pct", 0.0)
            action = ProposedAction(
                agent_name=self.name,
                agent_type=self.agent_type,
                action_type="price_change",
                description=(
                    f"Change price of {rec['product_id']} from "
                    f"${rec['current_price']:.2f} to ${rec['recommended_price']:.2f} "
                    f"({change_pct:+.1f}%)"
                ),
                parameters={
                    "product_id": rec["product_id"],
                    "current_price": rec["current_price"],
                    "new_price": rec["recommended_price"],
                    "change_pct": change_pct,
                    "product_count": 1,
                },
                reasoning=rec.get("reasoning", ""),
            )
            self._risk_assessor.assess(action)
            await self.propose_action(action)
            proposed.append(action)

        return AgentResult(
            task_id=context.task_id,
            agent_name=self.name,
            success=True,
            actions_proposed=len(proposed),
            summary=f"Proposed {len(proposed)} price changes.",
            data={
                "recommendations": recommendations,
                "proposed_actions": [a.model_dump(mode="json") for a in proposed],
            },
        )

    async def _fetch_channel_prices(
        self, context: AgentContext
    ) -> list[dict[str, Any]]:
        """Gather current prices from Shopify and Amazon."""
        prices: list[dict[str, Any]] = []
        if self._shopify:
            try:
                products = await self._shopify.get_products(limit=50)
                for p in products:
                    for v in p.get("variants", []):
                        prices.append(
                            {
                                "product_id": str(p.get("id", "")),
                                "variant_id": str(v.get("id", "")),
                                "title": p.get("title", ""),
                                "channel": "shopify",
                                "price": float(v.get("price", 0)),
                                "sku": v.get("sku", ""),
                            }
                        )
            except Exception as exc:
                self._log.warning("shopify_fetch_failed", error=str(exc))
        if self._amazon:
            try:
                sku_list = [p["sku"] for p in prices if p.get("sku")]
                if sku_list:
                    amazon_prices = await self._amazon.get_my_pricing(sku_list[:20])
                    for ap in amazon_prices:
                        prices.append(
                            {
                                "product_id": ap.get("SellerSKU", ""),
                                "channel": "amazon",
                                "price": float(
                                    ap.get("Product", {})
                                    .get("Offers", [{}])[0]
                                    .get("BuyingPrice", {})
                                    .get("ListingPrice", {})
                                    .get("Amount", 0)
                                ),
                                "sku": ap.get("SellerSKU", ""),
                            }
                        )
            except Exception as exc:
                self._log.warning("amazon_fetch_failed", error=str(exc))
        return prices

    async def _fetch_competitor_data(
        self, context: AgentContext
    ) -> list[dict[str, Any]]:
        """Fetch competitor pricing from Amazon."""
        if not self._amazon:
            return []
        asin_list = context.payload.get("asin_list", [])
        if not asin_list:
            return []
        try:
            return await self._amazon.get_competitive_pricing(asin_list)
        except Exception as exc:
            self._log.warning("competitor_fetch_failed", error=str(exc))
            return []

    async def _get_recommendations(
        self,
        channel_prices: list[dict[str, Any]],
        competitor_data: list[dict[str, Any]],
        context: AgentContext,
    ) -> list[dict[str, Any]]:
        """Use the Claude model to generate pricing recommendations."""
        user_msg = (
            "Here are the current prices across channels:\n"
            f"```json\n{json.dumps(channel_prices, indent=2)}\n```\n\n"
        )
        if competitor_data:
            user_msg += (
                "Here is competitor pricing data:\n"
                f"```json\n{json.dumps(competitor_data, indent=2)}\n```\n\n"
            )
        user_msg += (
            f"Max allowed price change: {self.config.guardrails.max_price_change_pct}%\n"
            "Provide your pricing recommendations as a JSON array."
        )

        try:
            raw_response = await self.call_model(
                system_prompt=PRICING_SYSTEM_PROMPT,
                user_message=user_msg,
                max_tokens=4096,
                temperature=0.0,
            )
            return json.loads(raw_response)
        except (json.JSONDecodeError, Exception) as exc:
            self._log.error("model_response_parse_error", error=str(exc))
            return []

    def create_price_changed_event(
        self,
        product_id: str,
        channel: str,
        old_price: float,
        new_price: float,
        merchant_id: str,
    ) -> PriceChanged:
        """Build a PriceChanged event after successful execution."""
        return PriceChanged(
            source_agent=self.name,
            merchant_id=merchant_id,
            product_id=product_id,
            channel=channel,
            old_price=old_price,
            new_price=new_price,
            reason="Pricing optimisation",
        )
