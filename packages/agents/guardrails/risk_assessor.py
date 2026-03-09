"""Classify the risk level of proposed agent actions."""

from __future__ import annotations

import structlog

from ..base_agent import ProposedAction, RiskLevel
from ..config import GuardrailThresholds

logger = structlog.get_logger()


class RiskAssessor:
    """Deterministic risk classifier based on action parameters.

    Risk classification rules
    -------------------------
    LOW:    Price change < medium_pct, inventory sync, analytics report
    MEDIUM: Price change medium_pct..max_pct, cross-channel reallocation,
            marketing adjustment
    HIGH:   Price change > max_pct, bulk change on >max_bulk products,
            any destructive operation
    """

    def __init__(self, thresholds: GuardrailThresholds | None = None) -> None:
        self._t = thresholds or GuardrailThresholds()

    def assess(self, action: ProposedAction) -> RiskLevel:
        """Return the risk level for *action*, also mutating ``action.risk_level``."""
        level = self._classify(action)
        action.risk_level = level
        logger.info(
            "risk_assessed",
            action_id=action.action_id,
            action_type=action.action_type,
            risk_level=level,
        )
        return level

    def _classify(self, action: ProposedAction) -> RiskLevel:
        params = action.parameters

        # --- Price changes ---
        if action.action_type in ("price_change", "bulk_price_change"):
            pct = abs(params.get("change_pct", 0.0))
            product_count = params.get("product_count", 1)
            if product_count > self._t.max_bulk_products:
                return RiskLevel.HIGH
            if pct > self._t.max_price_change_pct:
                return RiskLevel.HIGH
            if pct >= self._t.medium_price_change_pct:
                return RiskLevel.MEDIUM
            return RiskLevel.LOW

        # --- Inventory operations ---
        if action.action_type == "inventory_sync":
            return RiskLevel.LOW
        if action.action_type in ("inventory_reallocation", "cross_channel_reallocation"):
            product_count = params.get("product_count", 1)
            if product_count > self._t.max_bulk_products:
                return RiskLevel.HIGH
            return RiskLevel.MEDIUM
        if action.action_type == "bulk_inventory_change":
            return RiskLevel.HIGH

        # --- Analytics / reporting (always low) ---
        if action.action_type in (
            "analytics_report",
            "anomaly_alert",
            "performance_summary",
        ):
            return RiskLevel.LOW

        # --- Reorder alerts ---
        if action.action_type == "reorder_alert":
            return RiskLevel.LOW

        # --- Marketing ---
        if action.action_type == "marketing_adjustment":
            return RiskLevel.MEDIUM

        # --- Default: unknown actions are medium ---
        logger.warning("risk_unknown_action", action_type=action.action_type)
        return RiskLevel.MEDIUM
