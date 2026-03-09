"""Analytics pipeline: Ingest -> Analyse -> Report -> Alert.

Orchestrates data aggregation, anomaly detection, report generation,
and alert delivery.
"""

from __future__ import annotations

import time
from enum import StrEnum
from typing import Any

import structlog
from pydantic import BaseModel, Field

from ..analytics_agent import AnalyticsAgent
from ..base_agent import AgentContext
from ..events.event_bus import EventBus
from ..safety_agent import SafetyAgent
from ..tools.notification_tools import Notification, NotificationChannel, NotificationTools

logger = structlog.get_logger()


class AnalyticsStage(StrEnum):
    INGEST = "ingest"
    ANALYSE = "analyse"
    REPORT = "report"
    ALERT = "alert"
    COMPLETE = "complete"
    FAILED = "failed"


class AnalyticsPipelineResult(BaseModel):
    success: bool
    stage_reached: AnalyticsStage
    data_sources_ingested: int = 0
    anomalies_detected: int = 0
    reports_generated: int = 0
    alerts_sent: int = 0
    duration_ms: float = 0.0
    summary: str = ""
    errors: list[str] = Field(default_factory=list)
    details: dict[str, Any] = Field(default_factory=dict)


class AnalyticsPipeline:
    """Ingest -> Analyse -> Report -> Alert analytics flow."""

    def __init__(
        self,
        analytics_agent: AnalyticsAgent,
        safety_agent: SafetyAgent,
        event_bus: EventBus,
        notification_tools: NotificationTools | None = None,
    ) -> None:
        self._analytics = analytics_agent
        self._safety = safety_agent
        self._event_bus = event_bus
        self._notifications = notification_tools

    async def run(self, context: AgentContext) -> AnalyticsPipelineResult:
        start = time.monotonic()
        errors: list[str] = []
        report_type = context.payload.get("report_type", "daily")

        # Stage 1: Ingest - gather all raw data
        logger.info("analytics_pipeline_ingest", task_id=context.task_id)
        raw_data = await self._analytics._gather_data(
            context.merchant_id, report_type
        )
        data_sources = sum(1 for v in raw_data.values() if v)

        if data_sources == 0:
            return AnalyticsPipelineResult(
                success=True,
                stage_reached=AnalyticsStage.INGEST,
                duration_ms=(time.monotonic() - start) * 1000,
                errors=["No data sources returned data"],
            )

        # Stage 2: Analyse - detect anomalies and generate insights
        logger.info("analytics_pipeline_analyse", sources=data_sources)
        anomaly_data = await self._analytics._check_anomalies(context.merchant_id)
        raw_data["anomalies_detected"] = anomaly_data
        analysis = await self._analytics._analyse(raw_data, report_type)

        anomalies = analysis.get("anomalies", [])

        # Stage 3: Report - publish the analysis
        logger.info("analytics_pipeline_report", anomalies=len(anomalies))
        summary = analysis.get("summary", "")

        # Publish anomaly events
        for anomaly in anomalies:
            event = self._analytics.create_anomaly_event(
                anomaly_type=anomaly.get("type", "unknown"),
                severity=anomaly.get("severity", "warning"),
                description=anomaly.get("description", ""),
                merchant_id=context.merchant_id,
                affected_products=anomaly.get("affected_products", []),
            )
            await self._event_bus.publish(event)

        # Stage 4: Alert - send notifications for critical anomalies
        logger.info("analytics_pipeline_alert")
        alerts_sent = 0
        if self._notifications:
            # Send the report summary
            await self._notifications.send(
                Notification(
                    merchant_id=context.merchant_id,
                    channel=NotificationChannel.IN_APP,
                    severity="info",
                    title=f"{report_type.title()} Performance Report",
                    body=summary,
                )
            )
            alerts_sent += 1

            # Send alerts for critical anomalies
            critical = [a for a in anomalies if a.get("severity") == "critical"]
            for anomaly in critical:
                await self._notifications.send(
                    Notification(
                        merchant_id=context.merchant_id,
                        channel=NotificationChannel.SLACK,
                        severity="critical",
                        title=f"Anomaly: {anomaly.get('type', 'Unknown')}",
                        body=anomaly.get("description", ""),
                    )
                )
                alerts_sent += 1

        return AnalyticsPipelineResult(
            success=True,
            stage_reached=AnalyticsStage.COMPLETE,
            data_sources_ingested=data_sources,
            anomalies_detected=len(anomalies),
            reports_generated=1,
            alerts_sent=alerts_sent,
            duration_ms=(time.monotonic() - start) * 1000,
            summary=summary,
            details={"analysis": analysis, "recommendations": analysis.get("recommendations", [])},
        )
