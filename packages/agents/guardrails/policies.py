"""Autonomy policies that govern which actions require human approval."""

from __future__ import annotations

import structlog

from ..base_agent import ProposedAction, RiskLevel
from ..config import AutonomyLevel

logger = structlog.get_logger()


class ApprovalDecision:
    """Encapsulates the result of a policy check."""

    __slots__ = ("auto_approved", "requires_human", "reason")

    def __init__(
        self, auto_approved: bool, requires_human: bool, reason: str
    ) -> None:
        self.auto_approved = auto_approved
        self.requires_human = requires_human
        self.reason = reason

    def __repr__(self) -> str:
        return (
            f"ApprovalDecision(auto_approved={self.auto_approved}, "
            f"requires_human={self.requires_human}, reason={self.reason!r})"
        )


class AutonomyPolicy:
    """Determine whether an action can be auto-approved or needs human review.

    Autonomy levels
    ---------------
    LOW:    All actions require human approval.
    MEDIUM: Low-risk auto-approved; medium and high need approval.
    HIGH:   Low and medium auto-approved; only high-risk needs approval.
    """

    def __init__(self, level: AutonomyLevel = AutonomyLevel.MEDIUM) -> None:
        self._level = level

    @property
    def level(self) -> AutonomyLevel:
        return self._level

    @level.setter
    def level(self, value: AutonomyLevel) -> None:
        logger.info("autonomy_level_changed", old=self._level, new=value)
        self._level = value

    def evaluate(self, action: ProposedAction) -> ApprovalDecision:
        """Evaluate whether *action* can be auto-approved under the current policy."""
        risk = action.risk_level

        if self._level == AutonomyLevel.LOW:
            return ApprovalDecision(
                auto_approved=False,
                requires_human=True,
                reason=f"Autonomy=LOW: all actions require human approval (risk={risk})",
            )

        if self._level == AutonomyLevel.MEDIUM:
            if risk == RiskLevel.LOW:
                return ApprovalDecision(
                    auto_approved=True,
                    requires_human=False,
                    reason="Autonomy=MEDIUM: low-risk action auto-approved",
                )
            return ApprovalDecision(
                auto_approved=False,
                requires_human=True,
                reason=f"Autonomy=MEDIUM: {risk}-risk action requires human approval",
            )

        # HIGH autonomy
        if risk in (RiskLevel.LOW, RiskLevel.MEDIUM):
            return ApprovalDecision(
                auto_approved=True,
                requires_human=False,
                reason=f"Autonomy=HIGH: {risk}-risk action auto-approved",
            )
        return ApprovalDecision(
            auto_approved=False,
            requires_human=True,
            reason="Autonomy=HIGH: high-risk action requires human approval",
        )
