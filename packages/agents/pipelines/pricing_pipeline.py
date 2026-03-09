"""Pricing pipeline: Fetch -> Analyse -> Decide -> Execute.

Orchestrates the full pricing optimisation workflow as a sequential
pipeline with explicit stage transitions and error handling.
"""

from __future__ import annotations

import time
from enum import StrEnum
from typing import Any

import structlog
from pydantic import BaseModel, Field

from ..base_agent import AgentContext, ProposedAction, RiskLevel
from ..events.event_bus import EventBus
from ..events.event_types import PriceChanged
from ..guardrails.policies import AutonomyPolicy
from ..guardrails.risk_assessor import RiskAssessor
from ..pricing_agent import PricingAgent
from ..safety_agent import SafetyAgent

logger = structlog.get_logger()


class PipelineStage(StrEnum):
    FETCH = "fetch"
    ANALYSE = "analyse"
    DECIDE = "decide"
    EXECUTE = "execute"
    COMPLETE = "complete"
    FAILED = "failed"


class PricingPipelineResult(BaseModel):
    """Outcome of a pricing pipeline run."""

    success: bool
    stage_reached: PipelineStage
    products_analysed: int = 0
    changes_proposed: int = 0
    changes_approved: int = 0
    changes_executed: int = 0
    duration_ms: float = 0.0
    errors: list[str] = Field(default_factory=list)
    details: dict[str, Any] = Field(default_factory=dict)


class PricingPipeline:
    """Fetch -> Analyse -> Decide -> Execute pricing flow."""

    def __init__(
        self,
        pricing_agent: PricingAgent,
        safety_agent: SafetyAgent,
        event_bus: EventBus,
        risk_assessor: RiskAssessor | None = None,
    ) -> None:
        self._pricing = pricing_agent
        self._safety = safety_agent
        self._event_bus = event_bus
        self._risk_assessor = risk_assessor or RiskAssessor()

    async def run(self, context: AgentContext) -> PricingPipelineResult:
        start = time.monotonic()
        errors: list[str] = []

        # Stage 1: Fetch
        logger.info("pricing_pipeline_fetch", task_id=context.task_id)
        channel_prices = await self._pricing._fetch_channel_prices(context)
        if not channel_prices:
            return PricingPipelineResult(
                success=True,
                stage_reached=PipelineStage.FETCH,
                duration_ms=(time.monotonic() - start) * 1000,
                errors=["No channel prices available"],
            )

        # Stage 2: Analyse
        logger.info("pricing_pipeline_analyse", products=len(channel_prices))
        competitor_data = await self._pricing._fetch_competitor_data(context)
        recommendations = await self._pricing._get_recommendations(
            channel_prices, competitor_data, context
        )
        if not recommendations:
            return PricingPipelineResult(
                success=True,
                stage_reached=PipelineStage.ANALYSE,
                products_analysed=len(channel_prices),
                duration_ms=(time.monotonic() - start) * 1000,
            )

        # Stage 3: Decide (safety review)
        logger.info("pricing_pipeline_decide", recommendations=len(recommendations))
        approved_actions: list[tuple[ProposedAction, dict[str, Any]]] = []
        for rec in recommendations:
            action = ProposedAction(
                agent_name=self._pricing.name,
                agent_type=self._pricing.agent_type,
                action_type="price_change",
                description=f"Price {rec['product_id']}: ${rec['current_price']:.2f} -> ${rec['recommended_price']:.2f}",
                parameters={
                    "product_id": rec["product_id"],
                    "current_price": rec["current_price"],
                    "new_price": rec["recommended_price"],
                    "change_pct": rec.get("change_pct", 0.0),
                    "product_count": 1,
                },
                reasoning=rec.get("reasoning", ""),
            )
            self._risk_assessor.assess(action)
            review = await self._safety.review_action(action, context)
            if review.approved:
                approved_actions.append((action, rec))
            else:
                errors.append(f"Rejected {rec['product_id']}: {review.rejection_reason}")

        if not approved_actions:
            return PricingPipelineResult(
                success=True,
                stage_reached=PipelineStage.DECIDE,
                products_analysed=len(channel_prices),
                changes_proposed=len(recommendations),
                changes_approved=0,
                duration_ms=(time.monotonic() - start) * 1000,
                errors=errors,
            )

        # Stage 4: Execute
        logger.info("pricing_pipeline_execute", approved=len(approved_actions))
        executed = 0
        for action, rec in approved_actions:
            try:
                # In production, this would call shopify/amazon tools
                # to actually update the price
                event = self._pricing.create_price_changed_event(
                    product_id=rec["product_id"],
                    channel=rec.get("channel", "shopify"),
                    old_price=rec["current_price"],
                    new_price=rec["recommended_price"],
                    merchant_id=context.merchant_id,
                )
                await self._event_bus.publish(event)
                executed += 1
            except Exception as exc:
                errors.append(f"Execution failed for {rec['product_id']}: {exc}")

        return PricingPipelineResult(
            success=executed > 0,
            stage_reached=PipelineStage.COMPLETE if executed == len(approved_actions) else PipelineStage.EXECUTE,
            products_analysed=len(channel_prices),
            changes_proposed=len(recommendations),
            changes_approved=len(approved_actions),
            changes_executed=executed,
            duration_ms=(time.monotonic() - start) * 1000,
            errors=errors,
        )
