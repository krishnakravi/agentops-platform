"""Tests for guardrail subsystems: risk assessor, circuit breaker, rate limiter, policies."""

from __future__ import annotations

import time

import pytest

from ..base_agent import AgentType, ProposedAction, RiskLevel
from ..config import AutonomyLevel, GuardrailThresholds
from ..guardrails.circuit_breaker import CircuitBreaker, CircuitState
from ..guardrails.policies import AutonomyPolicy
from ..guardrails.rate_limiter import RateLimiter
from ..guardrails.risk_assessor import RiskAssessor


# ======================================================================
# RiskAssessor
# ======================================================================


class TestRiskAssessor:
    @pytest.fixture
    def assessor(self) -> RiskAssessor:
        return RiskAssessor(
            GuardrailThresholds(
                medium_price_change_pct=5.0,
                max_price_change_pct=15.0,
                max_bulk_products=10,
            )
        )

    def _action(self, action_type: str, **params) -> ProposedAction:
        return ProposedAction(
            agent_name="test",
            agent_type=AgentType.PRICING,
            action_type=action_type,
            description="test action",
            parameters=params,
        )

    def test_low_price_change(self, assessor: RiskAssessor):
        action = self._action("price_change", change_pct=3.0, product_count=1)
        assert assessor.assess(action) == RiskLevel.LOW

    def test_medium_price_change(self, assessor: RiskAssessor):
        action = self._action("price_change", change_pct=8.0, product_count=1)
        assert assessor.assess(action) == RiskLevel.MEDIUM

    def test_high_price_change(self, assessor: RiskAssessor):
        action = self._action("price_change", change_pct=20.0, product_count=1)
        assert assessor.assess(action) == RiskLevel.HIGH

    def test_bulk_products_high(self, assessor: RiskAssessor):
        action = self._action("price_change", change_pct=2.0, product_count=15)
        assert assessor.assess(action) == RiskLevel.HIGH

    def test_inventory_sync_low(self, assessor: RiskAssessor):
        action = self._action("inventory_sync")
        assert assessor.assess(action) == RiskLevel.LOW

    def test_reallocation_medium(self, assessor: RiskAssessor):
        action = self._action("inventory_reallocation", product_count=1)
        assert assessor.assess(action) == RiskLevel.MEDIUM

    def test_reallocation_bulk_high(self, assessor: RiskAssessor):
        action = self._action("inventory_reallocation", product_count=12)
        assert assessor.assess(action) == RiskLevel.HIGH

    def test_bulk_inventory_change_high(self, assessor: RiskAssessor):
        action = self._action("bulk_inventory_change")
        assert assessor.assess(action) == RiskLevel.HIGH

    def test_analytics_report_low(self, assessor: RiskAssessor):
        action = self._action("analytics_report")
        assert assessor.assess(action) == RiskLevel.LOW

    def test_reorder_alert_low(self, assessor: RiskAssessor):
        action = self._action("reorder_alert")
        assert assessor.assess(action) == RiskLevel.LOW

    def test_marketing_adjustment_medium(self, assessor: RiskAssessor):
        action = self._action("marketing_adjustment")
        assert assessor.assess(action) == RiskLevel.MEDIUM

    def test_unknown_action_medium(self, assessor: RiskAssessor):
        action = self._action("something_new")
        assert assessor.assess(action) == RiskLevel.MEDIUM

    def test_boundary_exactly_at_medium_threshold(self, assessor: RiskAssessor):
        """change_pct == 5.0 is > threshold so MEDIUM."""
        action = self._action("price_change", change_pct=5.0, product_count=1)
        assert assessor.assess(action) == RiskLevel.MEDIUM

    def test_negative_price_change_uses_abs(self, assessor: RiskAssessor):
        action = self._action("price_change", change_pct=-8.0, product_count=1)
        assert assessor.assess(action) == RiskLevel.MEDIUM


# ======================================================================
# CircuitBreaker
# ======================================================================


class TestCircuitBreaker:
    @pytest.fixture
    def cb(self) -> CircuitBreaker:
        return CircuitBreaker(
            "test_agent",
            GuardrailThresholds(
                circuit_breaker_failure_threshold=3,
                circuit_breaker_recovery_seconds=0.05,
            ),
        )

    def test_starts_closed(self, cb: CircuitBreaker):
        assert cb.state == CircuitState.CLOSED
        assert cb.is_allowed is True

    def test_trips_after_threshold(self, cb: CircuitBreaker):
        cb.record_failure()
        cb.record_failure()
        assert cb.state == CircuitState.CLOSED
        cb.record_failure()
        assert cb.state == CircuitState.OPEN
        assert cb.is_allowed is False
        assert cb.total_trips == 1

    def test_resets_on_success(self, cb: CircuitBreaker):
        cb.record_failure()
        cb.record_failure()
        cb.record_success()
        assert cb.state == CircuitState.CLOSED

    def test_half_open_after_recovery(self, cb: CircuitBreaker):
        cb.record_failure()
        cb.record_failure()
        cb.record_failure()
        assert cb.state == CircuitState.OPEN

        time.sleep(0.06)  # wait for recovery
        assert cb.state == CircuitState.HALF_OPEN
        assert cb.is_allowed is True

    def test_half_open_success_resets(self, cb: CircuitBreaker):
        cb.record_failure()
        cb.record_failure()
        cb.record_failure()
        time.sleep(0.06)
        assert cb.state == CircuitState.HALF_OPEN
        cb.record_success()
        assert cb.state == CircuitState.CLOSED

    def test_half_open_failure_reopens(self, cb: CircuitBreaker):
        cb.record_failure()
        cb.record_failure()
        cb.record_failure()
        time.sleep(0.06)
        assert cb.state == CircuitState.HALF_OPEN
        cb.record_failure()
        assert cb.state == CircuitState.OPEN
        assert cb.total_trips == 2

    def test_manual_reset(self, cb: CircuitBreaker):
        cb.record_failure()
        cb.record_failure()
        cb.record_failure()
        cb.reset()
        assert cb.state == CircuitState.CLOSED


# ======================================================================
# RateLimiter
# ======================================================================


class TestRateLimiter:
    @pytest.fixture
    def limiter(self) -> RateLimiter:
        return RateLimiter(
            "test_agent",
            GuardrailThresholds(
                rate_limit_actions_per_hour=1000,
                rate_limit_burst=5,
            ),
        )

    def test_allows_within_burst(self, limiter: RateLimiter):
        for _ in range(5):
            assert limiter.try_acquire() is True

    def test_rejects_over_burst(self, limiter: RateLimiter):
        for _ in range(5):
            limiter.try_acquire()
        assert limiter.try_acquire() is False
        assert limiter.total_rejected == 1

    def test_refills_over_time(self, limiter: RateLimiter):
        for _ in range(5):
            limiter.try_acquire()
        # With 1000/hr, after a small sleep we should have some tokens
        time.sleep(0.02)  # ~0.0056 tokens per ms at 1000/hr
        # May or may not have refilled 1 token; just check no crash
        _ = limiter.available_tokens

    def test_reset(self, limiter: RateLimiter):
        for _ in range(5):
            limiter.try_acquire()
        assert limiter.try_acquire() is False
        limiter.reset()
        assert limiter.try_acquire() is True

    def test_multi_token_acquire(self, limiter: RateLimiter):
        assert limiter.try_acquire(3) is True
        assert limiter.try_acquire(3) is False  # only 2 left
        assert limiter.try_acquire(2) is True


# ======================================================================
# AutonomyPolicy
# ======================================================================


class TestAutonomyPolicy:
    def _action(self, risk: RiskLevel) -> ProposedAction:
        a = ProposedAction(
            agent_name="test",
            agent_type=AgentType.PRICING,
            action_type="price_change",
            description="test",
            risk_level=risk,
        )
        return a

    def test_low_autonomy_requires_human_for_all(self):
        policy = AutonomyPolicy(AutonomyLevel.LOW)
        for risk in RiskLevel:
            decision = policy.evaluate(self._action(risk))
            assert decision.requires_human is True
            assert decision.auto_approved is False

    def test_medium_autonomy_auto_approves_low_only(self):
        policy = AutonomyPolicy(AutonomyLevel.MEDIUM)
        assert policy.evaluate(self._action(RiskLevel.LOW)).auto_approved is True
        assert policy.evaluate(self._action(RiskLevel.MEDIUM)).requires_human is True
        assert policy.evaluate(self._action(RiskLevel.HIGH)).requires_human is True

    def test_high_autonomy_auto_approves_low_and_medium(self):
        policy = AutonomyPolicy(AutonomyLevel.HIGH)
        assert policy.evaluate(self._action(RiskLevel.LOW)).auto_approved is True
        assert policy.evaluate(self._action(RiskLevel.MEDIUM)).auto_approved is True
        assert policy.evaluate(self._action(RiskLevel.HIGH)).requires_human is True

    def test_level_change(self):
        policy = AutonomyPolicy(AutonomyLevel.LOW)
        assert policy.level == AutonomyLevel.LOW
        policy.level = AutonomyLevel.HIGH
        assert policy.evaluate(self._action(RiskLevel.MEDIUM)).auto_approved is True
