"""Circuit breaker: stops an agent when too many consecutive failures occur."""

from __future__ import annotations

import time
from enum import StrEnum

import structlog

from ..config import GuardrailThresholds

logger = structlog.get_logger()


class CircuitState(StrEnum):
    CLOSED = "closed"        # Normal operation
    OPEN = "open"            # Tripped - all actions blocked
    HALF_OPEN = "half_open"  # Recovery probe - allow one test action


class CircuitBreaker:
    """Per-agent circuit breaker.

    State machine
    -------------
    CLOSED  --[N consecutive failures]--> OPEN
    OPEN    --[recovery_seconds elapsed]-> HALF_OPEN
    HALF_OPEN --[success]---------------> CLOSED
    HALF_OPEN --[failure]---------------> OPEN
    """

    def __init__(
        self,
        agent_name: str,
        thresholds: GuardrailThresholds | None = None,
    ) -> None:
        t = thresholds or GuardrailThresholds()
        self.agent_name = agent_name
        self._failure_threshold = t.circuit_breaker_failure_threshold
        self._recovery_seconds = t.circuit_breaker_recovery_seconds

        self._state = CircuitState.CLOSED
        self._consecutive_failures = 0
        self._last_failure_time: float = 0.0
        self._total_trips = 0

    @property
    def state(self) -> CircuitState:
        # Transition OPEN -> HALF_OPEN when recovery time has elapsed
        if self._state == CircuitState.OPEN:
            elapsed = time.monotonic() - self._last_failure_time
            if elapsed >= self._recovery_seconds:
                self._state = CircuitState.HALF_OPEN
                logger.info(
                    "circuit_half_open",
                    agent=self.agent_name,
                    elapsed=elapsed,
                )
        return self._state

    @property
    def is_allowed(self) -> bool:
        """Whether the agent is allowed to perform an action right now."""
        return self.state in (CircuitState.CLOSED, CircuitState.HALF_OPEN)

    @property
    def total_trips(self) -> int:
        return self._total_trips

    def record_success(self) -> None:
        """Record a successful action."""
        if self._state == CircuitState.HALF_OPEN:
            logger.info("circuit_reset", agent=self.agent_name)
        self._state = CircuitState.CLOSED
        self._consecutive_failures = 0

    def record_failure(self) -> None:
        """Record a failed action, potentially tripping the breaker."""
        self._consecutive_failures += 1
        self._last_failure_time = time.monotonic()

        if self._state == CircuitState.HALF_OPEN:
            # Failed during probe -> re-open
            self._state = CircuitState.OPEN
            self._total_trips += 1
            logger.warning(
                "circuit_reopened",
                agent=self.agent_name,
                failures=self._consecutive_failures,
            )
        elif self._consecutive_failures >= self._failure_threshold:
            self._state = CircuitState.OPEN
            self._total_trips += 1
            logger.warning(
                "circuit_tripped",
                agent=self.agent_name,
                failures=self._consecutive_failures,
            )

    def reset(self) -> None:
        """Manually reset the circuit breaker."""
        self._state = CircuitState.CLOSED
        self._consecutive_failures = 0
        logger.info("circuit_manual_reset", agent=self.agent_name)
