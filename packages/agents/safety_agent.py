"""Safety agent: reviews ALL proposed actions before execution.

Uses the Opus model for careful reasoning. Classifies risk, checks for
inter-agent conflicts, and applies the autonomy policy to decide whether
an action can proceed automatically or needs human review.
"""

from __future__ import annotations

import json
from typing import Any

import structlog

from .base_agent import (
    ActionResult,
    AgentContext,
    AgentResult,
    AgentType,
    BaseAgent,
    ProposedAction,
    RiskLevel,
)
from .config import AgentConfig, AutonomyLevel, ModelId
from .events.event_types import ActionApproved, ActionRejected
from .guardrails.policies import AutonomyPolicy
from .guardrails.risk_assessor import RiskAssessor

logger = structlog.get_logger()

SAFETY_SYSTEM_PROMPT = """\
You are a safety review agent for an autonomous e-commerce platform.
Your job is to evaluate proposed actions for safety, correctness, and
potential negative consequences.

For each action, assess:
1. Is the action reasonable given the data?
2. Could it cause financial harm (e.g., pricing too low)?
3. Are there conflicts with other concurrent actions?
4. Does the reasoning support the proposed change?

Respond with valid JSON:
{
  "approved": true/false,
  "risk_assessment": "low|medium|high",
  "reasoning": "...",
  "concerns": ["..."],
  "conditions": ["any conditions for approval"]
}
"""


class SafetyAgent(BaseAgent):
    """Reviews all proposed actions before they are executed."""

    name = "safety_agent"
    agent_type = AgentType.SAFETY
    model = ModelId.OPUS

    def __init__(
        self,
        config: AgentConfig,
        risk_assessor: RiskAssessor | None = None,
        autonomy_policy: AutonomyPolicy | None = None,
    ) -> None:
        super().__init__(config)
        self._risk_assessor = risk_assessor or RiskAssessor(config.guardrails)
        self._policy = autonomy_policy or AutonomyPolicy(config.autonomy_level)
        self._pending_actions: list[ProposedAction] = []
        self._review_history: list[ActionResult] = []

    @property
    def pending_actions(self) -> list[ProposedAction]:
        return list(self._pending_actions)

    @property
    def review_history(self) -> list[ActionResult]:
        return list(self._review_history)

    async def _execute(self, context: AgentContext) -> AgentResult:
        """Review all actions in the context payload."""
        actions_data = context.payload.get("actions", [])
        if not actions_data:
            return AgentResult(
                task_id=context.task_id,
                agent_name=self.name,
                success=True,
                summary="No actions to review.",
            )

        actions = [ProposedAction(**a) if isinstance(a, dict) else a for a in actions_data]
        results: list[ActionResult] = []
        approved_count = 0
        rejected_count = 0

        for action in actions:
            result = await self.review_action(action, context)
            results.append(result)
            if result.approved:
                approved_count += 1
            else:
                rejected_count += 1

        return AgentResult(
            task_id=context.task_id,
            agent_name=self.name,
            success=True,
            actions_proposed=len(actions),
            actions_executed=approved_count,
            actions_rejected=rejected_count,
            summary=(
                f"Reviewed {len(actions)} actions: "
                f"{approved_count} approved, {rejected_count} rejected."
            ),
            data={"reviews": [r.model_dump(mode="json") for r in results]},
        )

    async def review_action(
        self,
        action: ProposedAction,
        context: AgentContext | None = None,
    ) -> ActionResult:
        """Review a single proposed action.

        Flow:
        1. Classify risk via RiskAssessor.
        2. Check autonomy policy for auto-approve eligibility.
        3. For medium/high risk, consult the model for deeper analysis.
        4. Check for cross-action conflicts.
        5. Return approval decision.
        """
        self._log.info(
            "review_started",
            action_id=action.action_id,
            action_type=action.action_type,
        )

        # Step 1: Classify risk
        risk_level = self._risk_assessor.assess(action)

        # Step 2: Check policy
        decision = self._policy.evaluate(action)
        if decision.auto_approved:
            result = ActionResult(
                action_id=action.action_id,
                approved=True,
                reviewed_by=self.name,
            )
            self._review_history.append(result)
            self._log.info(
                "action_auto_approved",
                action_id=action.action_id,
                reason=decision.reason,
            )
            return result

        # Step 3: For non-auto-approved, do deeper model-based review
        model_review = await self._model_review(action)

        # Step 4: Check conflicts
        conflicts = self._check_conflicts(action)
        if conflicts:
            model_review["concerns"] = model_review.get("concerns", []) + conflicts
            model_review["approved"] = False
            model_review["reasoning"] += f" Conflicts detected: {'; '.join(conflicts)}"

        approved = model_review.get("approved", False)
        rejection_reason = ""
        if not approved:
            concerns = model_review.get("concerns", [])
            rejection_reason = model_review.get("reasoning", "")
            if concerns:
                rejection_reason += f" Concerns: {'; '.join(concerns)}"

        result = ActionResult(
            action_id=action.action_id,
            approved=approved,
            reviewed_by=self.name,
            rejection_reason=rejection_reason,
        )
        self._review_history.append(result)

        if approved:
            self._log.info("action_approved", action_id=action.action_id)
        else:
            self._log.warning(
                "action_rejected",
                action_id=action.action_id,
                reason=rejection_reason,
            )

        return result

    async def _model_review(self, action: ProposedAction) -> dict[str, Any]:
        """Ask the Opus model to evaluate an action."""
        user_msg = (
            "Review this proposed action:\n"
            f"```json\n{action.model_dump_json(indent=2)}\n```\n\n"
            "Recent actions by the same agent:\n"
            f"```json\n{json.dumps([r.model_dump(mode='json') for r in self._review_history[-5:]], indent=2, default=str)}\n```"
        )
        try:
            raw = await self.call_model(
                system_prompt=SAFETY_SYSTEM_PROMPT,
                user_message=user_msg,
                max_tokens=2048,
                temperature=0.0,
            )
            return json.loads(raw)
        except (json.JSONDecodeError, Exception) as exc:
            self._log.error("safety_model_error", error=str(exc))
            # Fail safe: reject if we can't evaluate
            return {
                "approved": False,
                "reasoning": f"Safety review failed: {exc}",
                "concerns": ["Model review unavailable"],
            }

    def _check_conflicts(self, action: ProposedAction) -> list[str]:
        """Check for conflicts between the proposed action and recent actions."""
        conflicts: list[str] = []

        # Check for price drop + low inventory conflict
        if action.action_type == "price_change":
            change_pct = action.parameters.get("change_pct", 0.0)
            if change_pct < 0:  # price decrease
                # Look for recent low-stock alerts on the same product
                product_id = action.parameters.get("product_id", "")
                for past in self._review_history[-20:]:
                    # We only have ActionResults here, so check pending
                    pass
                for pending in self._pending_actions:
                    if (
                        pending.action_type == "reorder_alert"
                        and pending.parameters.get("product_id") == product_id
                    ):
                        conflicts.append(
                            f"Price decrease on {product_id} conflicts with "
                            f"active low-stock alert (days remaining: "
                            f"{pending.parameters.get('days_remaining', '?')})"
                        )

        return conflicts

    def add_pending_action(self, action: ProposedAction) -> None:
        """Register an action as pending (used for conflict detection)."""
        self._pending_actions.append(action)

    def clear_pending(self) -> None:
        """Clear the pending action buffer."""
        self._pending_actions.clear()

    def create_approved_event(
        self, action_id: str, auto: bool, merchant_id: str
    ) -> ActionApproved:
        return ActionApproved(
            source_agent=self.name,
            merchant_id=merchant_id,
            action_id=action_id,
            reviewed_by=self.name,
            auto_approved=auto,
        )

    def create_rejected_event(
        self, action_id: str, reason: str, merchant_id: str
    ) -> ActionRejected:
        return ActionRejected(
            source_agent=self.name,
            merchant_id=merchant_id,
            action_id=action_id,
            reviewed_by=self.name,
            reason=reason,
        )
