"""Token-bucket rate limiter for agent actions."""

from __future__ import annotations

import time

import structlog

from ..config import GuardrailThresholds

logger = structlog.get_logger()


class RateLimiter:
    """Token-bucket rate limiter.

    Allows *rate* actions per hour with a burst capacity of *burst* tokens.
    Tokens refill continuously.
    """

    def __init__(
        self,
        agent_name: str,
        thresholds: GuardrailThresholds | None = None,
    ) -> None:
        t = thresholds or GuardrailThresholds()
        self.agent_name = agent_name
        self._rate_per_hour: float = float(t.rate_limit_actions_per_hour)
        self._burst: float = float(t.rate_limit_burst)
        self._tokens: float = self._burst
        self._last_refill: float = time.monotonic()
        self._total_rejected: int = 0

    @property
    def available_tokens(self) -> float:
        self._refill()
        return self._tokens

    @property
    def total_rejected(self) -> int:
        return self._total_rejected

    def _refill(self) -> None:
        now = time.monotonic()
        elapsed_hours = (now - self._last_refill) / 3600.0
        refill = elapsed_hours * self._rate_per_hour
        self._tokens = min(self._burst, self._tokens + refill)
        self._last_refill = now

    def try_acquire(self, tokens: float = 1.0) -> bool:
        """Attempt to consume *tokens*. Returns True if allowed."""
        self._refill()
        if self._tokens >= tokens:
            self._tokens -= tokens
            logger.debug(
                "rate_limit_acquired",
                agent=self.agent_name,
                remaining=round(self._tokens, 2),
            )
            return True
        self._total_rejected += 1
        logger.warning(
            "rate_limit_exceeded",
            agent=self.agent_name,
            requested=tokens,
            available=round(self._tokens, 2),
        )
        return False

    def reset(self) -> None:
        """Refill the bucket to burst capacity."""
        self._tokens = self._burst
        self._last_refill = time.monotonic()
