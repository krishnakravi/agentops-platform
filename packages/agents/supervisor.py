"""Supervisor agent: central orchestrator for the agent system.

Receives tasks/triggers, decomposes into subtasks, delegates to
specialised agents, collects results, handles cross-domain coordination,
and routes all actions through the safety agent before execution.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

import structlog

from .analytics_agent import AnalyticsAgent
from .base_agent import (
    ActionResult,
    AgentContext,
    AgentResult,
    AgentType,
    BaseAgent,
    ProposedAction,
)
from .config import AgentConfig, ModelId
from .events.event_bus import EventBus
from .events.event_types import AgentStatusChanged, EventType
from .guardrails.circuit_breaker import CircuitBreaker
from .guardrails.rate_limiter import RateLimiter
from .inventory_agent import InventoryAgent
from .pricing_agent import PricingAgent
from .safety_agent import SafetyAgent

logger = structlog.get_logger()


class Supervisor(BaseAgent):
    """Central orchestrator that coordinates all specialised agents.

    Responsibilities:
    - Receive and decompose incoming tasks.
    - Delegate subtasks to specialised agents.
    - Route proposed actions through the safety agent.
    - Enforce circuit breakers and rate limits.
    - Synthesise results and publish events.
    """

    name = "supervisor"
    agent_type = AgentType.SUPERVISOR
    model = ModelId.OPUS

    def __init__(
        self,
        config: AgentConfig,
        event_bus: EventBus | None = None,
        pricing_agent: PricingAgent | None = None,
        inventory_agent: InventoryAgent | None = None,
        analytics_agent: AnalyticsAgent | None = None,
        safety_agent: SafetyAgent | None = None,
    ) -> None:
        super().__init__(config)
        self.event_bus = event_bus or EventBus()
        self.pricing_agent = pricing_agent or PricingAgent(config)
        self.inventory_agent = inventory_agent or InventoryAgent(config)
        self.analytics_agent = analytics_agent or AnalyticsAgent(config)
        self.safety_agent = safety_agent or SafetyAgent(config)

        # Per-agent guardrails
        self._circuit_breakers: dict[str, CircuitBreaker] = {
            self.pricing_agent.name: CircuitBreaker(self.pricing_agent.name, config.guardrails),
            self.inventory_agent.name: CircuitBreaker(self.inventory_agent.name, config.guardrails),
            self.analytics_agent.name: CircuitBreaker(self.analytics_agent.name, config.guardrails),
        }
        self._rate_limiters: dict[str, RateLimiter] = {
            self.pricing_agent.name: RateLimiter(self.pricing_agent.name, config.guardrails),
            self.inventory_agent.name: RateLimiter(self.inventory_agent.name, config.guardrails),
            self.analytics_agent.name: RateLimiter(self.analytics_agent.name, config.guardrails),
        }

    async def _execute(self, context: AgentContext) -> AgentResult:
        """Decompose and delegate the incoming task."""
        task_type = context.payload.get("task_type", "full_cycle")
        self._log.info("supervisor_execute", task_type=task_type, trigger=context.trigger)

        if task_type == "pricing":
            return await self._run_pricing(context)
        elif task_type == "inventory":
            return await self._run_inventory(context)
        elif task_type == "analytics":
            return await self._run_analytics(context)
        elif task_type == "full_cycle":
            return await self._run_full_cycle(context)
        else:
            return AgentResult(
                task_id=context.task_id,
                agent_name=self.name,
                success=False,
                errors=[f"Unknown task type: {task_type}"],
            )

    # ------------------------------------------------------------------
    # Task runners
    # ------------------------------------------------------------------

    async def _run_pricing(self, context: AgentContext) -> AgentResult:
        """Run the pricing agent and process its proposed actions."""
        agent = self.pricing_agent
        if not self._pre_flight_check(agent.name):
            return AgentResult(
                task_id=context.task_id,
                agent_name=self.name,
                success=False,
                errors=[f"Agent {agent.name} blocked by guardrails."],
            )

        result = await agent.run(context)
        await self._process_proposed_actions(result, context)
        self._record_outcome(agent.name, result.success)
        return result

    async def _run_inventory(self, context: AgentContext) -> AgentResult:
        agent = self.inventory_agent
        if not self._pre_flight_check(agent.name):
            return AgentResult(
                task_id=context.task_id,
                agent_name=self.name,
                success=False,
                errors=[f"Agent {agent.name} blocked by guardrails."],
            )
        result = await agent.run(context)
        await self._process_proposed_actions(result, context)
        self._record_outcome(agent.name, result.success)
        return result

    async def _run_analytics(self, context: AgentContext) -> AgentResult:
        agent = self.analytics_agent
        if not self._pre_flight_check(agent.name):
            return AgentResult(
                task_id=context.task_id,
                agent_name=self.name,
                success=False,
                errors=[f"Agent {agent.name} blocked by guardrails."],
            )
        result = await agent.run(context)
        await self._process_proposed_actions(result, context)
        self._record_outcome(agent.name, result.success)
        return result

    async def _run_full_cycle(self, context: AgentContext) -> AgentResult:
        """Run all agents in a coordinated full cycle.

        Order matters: inventory first (to know stock), then pricing
        (informed by stock), then analytics (to capture the state).
        """
        results: list[AgentResult] = []
        total_proposed = 0
        total_executed = 0
        total_rejected = 0
        errors: list[str] = []

        for agent in [self.inventory_agent, self.pricing_agent, self.analytics_agent]:
            if not self._pre_flight_check(agent.name):
                errors.append(f"{agent.name} blocked by guardrails")
                continue
            sub_context = AgentContext(
                merchant_id=context.merchant_id,
                trigger=context.trigger,
                payload=context.payload,
                parent_task_id=context.task_id,
            )
            result = await agent.run(sub_context)
            await self._process_proposed_actions(result, context)
            self._record_outcome(agent.name, result.success)
            results.append(result)
            total_proposed += result.actions_proposed
            total_executed += result.actions_executed
            total_rejected += result.actions_rejected
            errors.extend(result.errors)

        summaries = [r.summary for r in results if r.summary]
        return AgentResult(
            task_id=context.task_id,
            agent_name=self.name,
            success=not errors or any(r.success for r in results),
            actions_proposed=total_proposed,
            actions_executed=total_executed,
            actions_rejected=total_rejected,
            summary=f"Full cycle complete. {' '.join(summaries)}",
            data={"sub_results": [r.model_dump(mode="json") for r in results]},
            errors=errors,
        )

    # ------------------------------------------------------------------
    # Safety routing
    # ------------------------------------------------------------------

    async def _process_proposed_actions(
        self, result: AgentResult, context: AgentContext
    ) -> None:
        """Route all proposed actions from a result through the safety agent."""
        proposed_actions = result.data.get("proposed_actions", [])
        if not proposed_actions:
            return

        # Feed all actions to safety agent
        safety_context = AgentContext(
            merchant_id=context.merchant_id,
            trigger="internal",
            payload={"actions": proposed_actions},
            parent_task_id=context.task_id,
        )
        safety_result = await self.safety_agent.run(safety_context)

        reviews = safety_result.data.get("reviews", [])
        approved_count = sum(1 for r in reviews if r.get("approved"))
        rejected_count = len(reviews) - approved_count

        result.actions_executed = approved_count
        result.actions_rejected = rejected_count

        # Publish events for approvals / rejections
        for review in reviews:
            action_id = review.get("action_id", "")
            if review.get("approved"):
                event = self.safety_agent.create_approved_event(
                    action_id=action_id,
                    auto=True,
                    merchant_id=context.merchant_id,
                )
            else:
                event = self.safety_agent.create_rejected_event(
                    action_id=action_id,
                    reason=review.get("rejection_reason", ""),
                    merchant_id=context.merchant_id,
                )
            await self.event_bus.publish(event)

    # ------------------------------------------------------------------
    # Guardrails
    # ------------------------------------------------------------------

    def _pre_flight_check(self, agent_name: str) -> bool:
        """Check circuit breaker and rate limiter before running an agent."""
        cb = self._circuit_breakers.get(agent_name)
        rl = self._rate_limiters.get(agent_name)

        if cb and not cb.is_allowed:
            self._log.warning("circuit_breaker_open", agent=agent_name)
            return False

        if rl and not rl.try_acquire():
            self._log.warning("rate_limit_exceeded", agent=agent_name)
            return False

        return True

    def _record_outcome(self, agent_name: str, success: bool) -> None:
        """Update circuit breaker state based on agent outcome."""
        cb = self._circuit_breakers.get(agent_name)
        if not cb:
            return
        if success:
            cb.record_success()
        else:
            cb.record_failure()

    # ------------------------------------------------------------------
    # Introspection
    # ------------------------------------------------------------------

    def get_agent_statuses(self) -> dict[str, str]:
        """Return current status of all managed agents."""
        return {
            self.pricing_agent.name: self.pricing_agent.status,
            self.inventory_agent.name: self.inventory_agent.status,
            self.analytics_agent.name: self.analytics_agent.status,
            self.safety_agent.name: self.safety_agent.status,
        }

    def get_circuit_breaker_states(self) -> dict[str, str]:
        return {name: cb.state for name, cb in self._circuit_breakers.items()}

    async def close(self) -> None:
        """Clean up all agents."""
        for agent in [
            self.pricing_agent,
            self.inventory_agent,
            self.analytics_agent,
            self.safety_agent,
        ]:
            await agent.close()
        await super().close()
