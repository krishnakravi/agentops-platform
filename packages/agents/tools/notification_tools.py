"""Alert and notification delivery tools."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from typing import Any

import httpx
import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class NotificationChannel(StrEnum):
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    IN_APP = "in_app"


class Notification(BaseModel):
    """A notification to be delivered to a merchant or operator."""

    merchant_id: str
    channel: NotificationChannel
    severity: str = "info"  # info | warning | critical
    title: str
    body: str
    action_url: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class NotificationTools:
    """Deliver notifications to merchants and operators via multiple channels."""

    def __init__(
        self,
        webhook_url: str = "",
        slack_webhook_url: str = "",
        api_base: str = "",
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._webhook_url = webhook_url
        self._slack_webhook_url = slack_webhook_url
        self._api_base = api_base
        self._client = http_client or httpx.AsyncClient(timeout=httpx.Timeout(10.0))
        self._sent: list[Notification] = []  # in-memory log for observability

    @property
    def sent_notifications(self) -> list[Notification]:
        return list(self._sent)

    async def send(self, notification: Notification) -> bool:
        """Route and deliver a notification. Returns True on success."""
        try:
            if notification.channel == NotificationChannel.SLACK:
                return await self._send_slack(notification)
            if notification.channel == NotificationChannel.WEBHOOK:
                return await self._send_webhook(notification)
            if notification.channel == NotificationChannel.IN_APP:
                return await self._send_in_app(notification)
            if notification.channel == NotificationChannel.EMAIL:
                return await self._send_email(notification)
            logger.warning("unknown_channel", channel=notification.channel)
            return False
        except Exception as exc:
            logger.error("notification_failed", error=str(exc), channel=notification.channel)
            return False

    async def _send_slack(self, n: Notification) -> bool:
        if not self._slack_webhook_url:
            logger.warning("slack_webhook_not_configured")
            return False
        severity_emoji = {"info": ":information_source:", "warning": ":warning:", "critical": ":rotating_light:"}.get(
            n.severity, ""
        )
        payload = {
            "text": f"{severity_emoji} *{n.title}*\n{n.body}",
            "attachments": [
                {
                    "color": {"info": "#36a64f", "warning": "#daa520", "critical": "#ff0000"}.get(n.severity, "#cccccc"),
                    "fields": [
                        {"title": "Merchant", "value": n.merchant_id, "short": True},
                        {"title": "Severity", "value": n.severity.upper(), "short": True},
                    ],
                }
            ],
        }
        if n.action_url:
            payload["attachments"][0]["actions"] = [
                {"type": "button", "text": "View Details", "url": n.action_url}
            ]
        resp = await self._client.post(self._slack_webhook_url, json=payload)
        resp.raise_for_status()
        self._sent.append(n)
        logger.info("notification_sent", channel="slack", title=n.title)
        return True

    async def _send_webhook(self, n: Notification) -> bool:
        if not self._webhook_url:
            logger.warning("webhook_url_not_configured")
            return False
        resp = await self._client.post(
            self._webhook_url,
            json=n.model_dump(mode="json"),
        )
        resp.raise_for_status()
        self._sent.append(n)
        logger.info("notification_sent", channel="webhook", title=n.title)
        return True

    async def _send_in_app(self, n: Notification) -> bool:
        if not self._api_base:
            logger.warning("api_base_not_configured")
            # Still record it locally for dashboard polling
            self._sent.append(n)
            return True
        resp = await self._client.post(
            f"{self._api_base}/api/notifications",
            json=n.model_dump(mode="json"),
        )
        resp.raise_for_status()
        self._sent.append(n)
        logger.info("notification_sent", channel="in_app", title=n.title)
        return True

    async def _send_email(self, n: Notification) -> bool:
        # In production, integrate with SendGrid / SES
        logger.info("email_notification_queued", title=n.title, merchant=n.merchant_id)
        self._sent.append(n)
        return True

    async def close(self) -> None:
        if not self._client.is_closed:
            await self._client.aclose()
