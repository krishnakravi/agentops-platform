"""Stripe tool wrappers for payment and financial data."""

from __future__ import annotations

from typing import Any

import httpx
import structlog

logger = structlog.get_logger()


class StripeTools:
    """Wrapper around the Stripe API for payment and financial operations."""

    def __init__(
        self,
        api_key: str,
        api_base: str = "https://api.stripe.com/v1",
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._api_base = api_base
        self._client = http_client or httpx.AsyncClient(
            base_url=api_base,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            timeout=httpx.Timeout(15.0),
        )

    async def get_balance(self) -> dict[str, Any]:
        """Get current Stripe balance."""
        resp = await self._client.get("/balance")
        resp.raise_for_status()
        return resp.json()

    async def list_charges(
        self,
        limit: int = 100,
        created_gte: int | None = None,
    ) -> list[dict[str, Any]]:
        """List recent charges, optionally filtered by creation time."""
        params: dict[str, Any] = {"limit": limit}
        if created_gte:
            params["created[gte]"] = created_gte
        resp = await self._client.get("/charges", params=params)
        resp.raise_for_status()
        return resp.json().get("data", [])

    async def list_refunds(
        self, limit: int = 100
    ) -> list[dict[str, Any]]:
        resp = await self._client.get("/refunds", params={"limit": limit})
        resp.raise_for_status()
        return resp.json().get("data", [])

    async def list_payouts(
        self, limit: int = 50
    ) -> list[dict[str, Any]]:
        resp = await self._client.get("/payouts", params={"limit": limit})
        resp.raise_for_status()
        return resp.json().get("data", [])

    async def get_balance_transactions(
        self,
        limit: int = 100,
        type_filter: str | None = None,
    ) -> list[dict[str, Any]]:
        """Get balance transaction history for revenue analysis."""
        params: dict[str, Any] = {"limit": limit}
        if type_filter:
            params["type"] = type_filter
        resp = await self._client.get("/balance_transactions", params=params)
        resp.raise_for_status()
        return resp.json().get("data", [])

    async def get_dispute_summary(self) -> dict[str, Any]:
        """Get open disputes summary."""
        resp = await self._client.get(
            "/disputes", params={"limit": 100, "status": "needs_response"}
        )
        resp.raise_for_status()
        disputes = resp.json().get("data", [])
        total_amount = sum(d.get("amount", 0) for d in disputes)
        return {
            "open_disputes": len(disputes),
            "total_amount_cents": total_amount,
            "disputes": disputes,
        }

    async def close(self) -> None:
        if not self._client.is_closed:
            await self._client.aclose()
