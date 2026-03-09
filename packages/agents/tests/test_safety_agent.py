"""Tests for the safety agent."""

from __future__ import annotations

import json

import pytest
import respx

from ..base_agent import AgentContext, AgentType, ProposedAction, RiskLevel
from ..config import AgentConfig, AutonomyLevel
from ..guardrails.policies import AutonomyPolicy
from ..guardrails.risk_assessor import RiskAssessor
from ..safety_agent import SafetyAgent
from .conftest import mock_model_response


@pytest.fixture
def safety_agent(agent_config: AgentConfig) -> SafetyAgent:
    return SafetyAgent(config=agent_config)


def _make_action(
    action_type: str = "price_change",
    change_pct: float = 3.0,
    product_count: int = 1,
    product_id: str = "p1",
) -> ProposedAction:
    return ProposedAction(
        agent_name="pricing_agent",
        agent_type=AgentType.PRICING,
        action_type=action_type,
        description=f"Test action on {product_id}",
        parameters={
            "product_id": product_id,
            "change_pct": change_pct,
            "product_count": product_count,
        },
        reasoning="Test reasoning",
    )


class TestSafetyAgent:
    async def test_low_risk_auto_approved_medium_autonomy(
        self, safety_agent: SafetyAgent
    ):
        """Low-risk actions should be auto-approved under MEDIUM autonomy."""
        action = _make_action(change_pct=2.0)
        result = await safety_agent.review_action(action)
        assert result.approved is True

    async def test_medium_risk_needs_model_review(
        self, safety_agent: SafetyAgent, mock_anthropic
    ):
        """Medium-risk actions go to model review under MEDIUM autonomy."""
        model_response = json.dumps({
            "approved": True,
            "risk_assessment": "medium",
            "reasoning": "Change is within acceptable bounds.",
            "concerns": [],
            "conditions": [],
        })
        mock_model_response(mock_anthropic, model_response)

        action = _make_action(change_pct=8.0)
        result = await safety_agent.review_action(action)
        assert result.approved is True

    async def test_model_rejection(
        self, safety_agent: SafetyAgent, mock_anthropic
    ):
        """When the model says no, the action is rejected."""
        model_response = json.dumps({
            "approved": False,
            "risk_assessment": "high",
            "reasoning": "Price change too aggressive for current market conditions.",
            "concerns": ["May trigger price war", "Below competitor floor"],
            "conditions": [],
        })
        mock_model_response(mock_anthropic, model_response)

        action = _make_action(change_pct=12.0)
        result = await safety_agent.review_action(action)
        assert result.approved is False
        assert "price war" in result.rejection_reason.lower() or "aggressive" in result.rejection_reason.lower()

    async def test_high_risk_rejected_under_medium_autonomy(
        self, safety_agent: SafetyAgent, mock_anthropic
    ):
        """HIGH-risk actions should be reviewed (not auto-approved) under MEDIUM autonomy."""
        model_response = json.dumps({
            "approved": False,
            "risk_assessment": "high",
            "reasoning": "Bulk change too risky.",
            "concerns": ["Affects too many products"],
            "conditions": [],
        })
        mock_model_response(mock_anthropic, model_response)

        action = _make_action(change_pct=20.0, product_count=15)
        result = await safety_agent.review_action(action)
        assert result.approved is False

    async def test_low_autonomy_blocks_everything(self, agent_config: AgentConfig, mock_anthropic):
        """Under LOW autonomy, even low-risk actions need human approval -> model review."""
        agent_config.autonomy_level = AutonomyLevel.LOW
        agent = SafetyAgent(
            config=agent_config,
            autonomy_policy=AutonomyPolicy(AutonomyLevel.LOW),
        )
        model_response = json.dumps({
            "approved": False,
            "risk_assessment": "low",
            "reasoning": "All actions require human approval under LOW autonomy.",
            "concerns": [],
            "conditions": [],
        })
        mock_model_response(mock_anthropic, model_response)

        action = _make_action(change_pct=1.0)
        result = await agent.review_action(action)
        assert result.approved is False

    async def test_high_autonomy_auto_approves_medium(self, agent_config: AgentConfig):
        """Under HIGH autonomy, medium-risk is auto-approved."""
        agent = SafetyAgent(
            config=agent_config,
            autonomy_policy=AutonomyPolicy(AutonomyLevel.HIGH),
        )
        action = _make_action(change_pct=8.0)
        result = await agent.review_action(action)
        assert result.approved is True

    async def test_conflict_detection_price_drop_low_stock(
        self, safety_agent: SafetyAgent, mock_anthropic
    ):
        """A price decrease should conflict with a pending low-stock alert."""
        # Register a pending low-stock alert
        alert_action = _make_action(
            action_type="reorder_alert",
            product_id="p1",
        )
        alert_action.parameters["days_remaining"] = 3
        safety_agent.add_pending_action(alert_action)

        # Model would approve in isolation, but conflicts override
        model_response = json.dumps({
            "approved": True,
            "risk_assessment": "medium",
            "reasoning": "Looks okay individually.",
            "concerns": [],
            "conditions": [],
        })
        mock_model_response(mock_anthropic, model_response)

        price_action = _make_action(action_type="price_change", change_pct=-10.0, product_id="p1")
        result = await safety_agent.review_action(price_action)

        # Should be rejected due to conflict
        assert result.approved is False
        assert "conflict" in result.rejection_reason.lower()

    async def test_review_history_tracking(self, safety_agent: SafetyAgent):
        """The agent should maintain a history of reviews."""
        action1 = _make_action(change_pct=1.0)
        action2 = _make_action(change_pct=2.0, product_id="p2")

        await safety_agent.review_action(action1)
        await safety_agent.review_action(action2)

        assert len(safety_agent.review_history) == 2

    async def test_batch_review_via_execute(
        self, safety_agent: SafetyAgent, mock_anthropic
    ):
        """Running the agent with a batch of actions reviews all of them."""
        mock_model_response(
            mock_anthropic,
            json.dumps({
                "approved": True,
                "risk_assessment": "medium",
                "reasoning": "OK",
                "concerns": [],
                "conditions": [],
            }),
        )

        actions = [
            _make_action(change_pct=1.0).model_dump(mode="json"),
            _make_action(change_pct=7.0, product_id="p2").model_dump(mode="json"),
        ]
        context = AgentContext(
            merchant_id="m1",
            payload={"actions": actions},
        )
        result = await safety_agent.run(context)

        assert result.success is True
        # Low-risk auto-approved + medium-risk model-approved
        assert result.actions_proposed == 2

    async def test_event_creation(self, safety_agent: SafetyAgent):
        approved = safety_agent.create_approved_event("a1", True, "m1")
        assert approved.auto_approved is True
        assert approved.action_id == "a1"

        rejected = safety_agent.create_rejected_event("a2", "too risky", "m1")
        assert rejected.reason == "too risky"
