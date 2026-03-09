"""Data analysis and reporting agent.

Aggregates sales data, detects anomalies, generates performance summaries,
and calculates agent ROI metrics. Uses Haiku for fast, cost-effective
data crunching.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

import structlog

from .base_agent import (
    AgentContext,
    AgentResult,
    AgentType,
    BaseAgent,
    ProposedAction,
)
from .config import AgentConfig, ModelId
from .events.event_types import AlertCreated, AnomalyDetected
from .guardrails.risk_assessor import RiskAssessor
from .tools.analytics_tools import AnalyticsTools
from .tools.stripe_tools import StripeTools

logger = structlog.get_logger()

ANALYTICS_SYSTEM_PROMPT = """\
You are an analytics agent for a multi-channel e-commerce platform.
Analyse the provided sales data, identify trends and anomalies,
and produce a concise performance summary.

Output valid JSON with this structure:
{
  "summary": "Brief narrative summary of performance",
  "key_metrics": {
    "total_revenue": 0.0,
    "revenue_change_pct": 0.0,
    "total_orders": 0,
    "avg_order_value": 0.0,
    "top_products": ["..."],
    "underperforming_products": ["..."]
  },
  "anomalies": [
    {
      "type": "revenue_drop|revenue_spike|velocity_change|refund_spike",
      "severity": "info|warning|critical",
      "description": "...",
      "affected_products": ["..."],
      "data_points": {}
    }
  ],
  "recommendations": ["..."]
}
"""


class AnalyticsAgent(BaseAgent):
    """Specialised agent for data analysis and reporting."""

    name = "analytics_agent"
    agent_type = AgentType.ANALYTICS
    model = ModelId.HAIKU

    def __init__(
        self,
        config: AgentConfig,
        analytics_tools: AnalyticsTools | None = None,
        stripe_tools: StripeTools | None = None,
        risk_assessor: RiskAssessor | None = None,
    ) -> None:
        super().__init__(config)
        self._analytics = analytics_tools
        self._stripe = stripe_tools
        self._risk_assessor = risk_assessor or RiskAssessor(config.guardrails)

    async def _execute(self, context: AgentContext) -> AgentResult:
        merchant_id = context.merchant_id
        report_type = context.payload.get("report_type", "daily")

        # Step 1: Gather raw data
        raw_data = await self._gather_data(merchant_id, report_type)

        # Step 2: Check for anomalies
        anomaly_data = await self._check_anomalies(merchant_id)
        raw_data["anomalies_detected"] = anomaly_data

        # Step 3: Ask model for analysis
        analysis = await self._analyse(raw_data, report_type)

        # Step 4: Create proposed actions for anomalies and reports
        proposed: list[ProposedAction] = []

        # Report action
        report_action = ProposedAction(
            agent_name=self.name,
            agent_type=self.agent_type,
            action_type="analytics_report",
            description=f"{report_type.title()} performance report for {merchant_id}",
            parameters={"report_type": report_type, "analysis": analysis},
            reasoning="Scheduled analytics report generation.",
        )
        self._risk_assessor.assess(report_action)
        await self.propose_action(report_action)
        proposed.append(report_action)

        # Anomaly alerts
        for anomaly in analysis.get("anomalies", []):
            alert_action = ProposedAction(
                agent_name=self.name,
                agent_type=self.agent_type,
                action_type="anomaly_alert",
                description=anomaly.get("description", "Anomaly detected"),
                parameters={
                    "anomaly_type": anomaly.get("type", "unknown"),
                    "severity": anomaly.get("severity", "warning"),
                    "affected_products": anomaly.get("affected_products", []),
                    "data_points": anomaly.get("data_points", {}),
                },
                reasoning=anomaly.get("description", ""),
            )
            self._risk_assessor.assess(alert_action)
            await self.propose_action(alert_action)
            proposed.append(alert_action)

        return AgentResult(
            task_id=context.task_id,
            agent_name=self.name,
            success=True,
            actions_proposed=len(proposed),
            summary=analysis.get("summary", f"{report_type.title()} report generated."),
            data={"analysis": analysis, "raw_data_keys": list(raw_data.keys())},
        )

    async def _gather_data(
        self, merchant_id: str, report_type: str
    ) -> dict[str, Any]:
        """Collect sales and financial data for the report period."""
        now = datetime.now(timezone.utc)
        if report_type == "weekly":
            start = now - timedelta(days=7)
        elif report_type == "monthly":
            start = now - timedelta(days=30)
        else:
            start = now - timedelta(days=1)

        data: dict[str, Any] = {"period_start": start.isoformat(), "period_end": now.isoformat()}

        if self._analytics:
            try:
                data["sales_summary"] = await self._analytics.get_sales_summary(
                    merchant_id, start, now
                )
                data["product_performance"] = await self._analytics.get_product_performance(
                    merchant_id, start, now
                )
                data["channel_breakdown"] = await self._analytics.get_channel_breakdown(
                    merchant_id, start, now
                )
            except Exception as exc:
                self._log.warning("analytics_data_failed", error=str(exc))

        if self._stripe:
            try:
                data["stripe_balance"] = await self._stripe.get_balance()
                data["dispute_summary"] = await self._stripe.get_dispute_summary()
            except Exception as exc:
                self._log.warning("stripe_data_failed", error=str(exc))

        return data

    async def _check_anomalies(self, merchant_id: str) -> list[dict[str, Any]]:
        if not self._analytics:
            return []
        try:
            return await self._analytics.detect_anomalies(merchant_id)
        except Exception as exc:
            self._log.warning("anomaly_check_failed", error=str(exc))
            return []

    async def _analyse(
        self, raw_data: dict[str, Any], report_type: str
    ) -> dict[str, Any]:
        user_msg = (
            f"Report type: {report_type}\n\n"
            f"Raw data:\n```json\n{json.dumps(raw_data, indent=2, default=str)}\n```\n\n"
            "Produce the performance analysis."
        )
        try:
            raw = await self.call_model(
                system_prompt=ANALYTICS_SYSTEM_PROMPT,
                user_message=user_msg,
                max_tokens=4096,
            )
            return json.loads(raw)
        except (json.JSONDecodeError, Exception) as exc:
            self._log.error("model_parse_error", error=str(exc))
            return {
                "summary": "Analysis could not be generated.",
                "key_metrics": {},
                "anomalies": [],
                "recommendations": [],
            }

    def create_anomaly_event(
        self,
        anomaly_type: str,
        severity: str,
        description: str,
        merchant_id: str,
        affected_products: list[str] | None = None,
    ) -> AnomalyDetected:
        return AnomalyDetected(
            source_agent=self.name,
            merchant_id=merchant_id,
            anomaly_type=anomaly_type,
            severity=severity,
            description=description,
            affected_products=affected_products or [],
        )
