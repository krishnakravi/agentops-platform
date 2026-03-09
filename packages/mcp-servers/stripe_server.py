"""Stripe MCP Server integration.

Connects to Stripe API for payment processing, subscription management,
revenue analytics, and financial reporting.
"""

import time
from datetime import datetime, timezone
from typing import Any

import httpx

from .base import (
    BaseMCPServer,
    ConnectionStatus,
    MCPToolResult,
    OrderData,
    ProductData,
)


class StripeMCPServer(BaseMCPServer):
    """Stripe API integration for payment and revenue operations."""

    STRIPE_API_BASE = "https://api.stripe.com/v1"

    def __init__(
        self,
        api_key: str | None = None,
        config: dict[str, Any] | None = None,
    ):
        super().__init__(api_key=api_key, config=config)
        self._client: httpx.AsyncClient | None = None

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/x-www-form-urlencoded",
        }

    async def connect(self) -> bool:
        try:
            self._client = httpx.AsyncClient(
                base_url=self.STRIPE_API_BASE,
                headers=self._headers,
                timeout=30.0,
            )
            healthy = await self.health_check()
            if healthy:
                self._status = ConnectionStatus.CONNECTED
            return healthy
        except Exception:
            self._status = ConnectionStatus.ERROR
            return False

    async def disconnect(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None
        self._status = ConnectionStatus.DISCONNECTED

    async def health_check(self) -> bool:
        if not self._client:
            return False
        try:
            response = await self._client.get("/balance")
            return response.status_code == 200
        except Exception:
            return False

    async def get_products(self, limit: int = 50, offset: int = 0) -> list[ProductData]:
        if not self._client:
            return []
        try:
            response = await self._client.get(
                "/products",
                params={"limit": limit, "active": "true"},
            )
            if response.status_code != 200:
                return []
            data = response.json()
            products = []
            for product in data.get("data", []):
                default_price = product.get("default_price")
                price_amount = 0.0
                if isinstance(default_price, dict):
                    price_amount = default_price.get("unit_amount", 0) / 100
                products.append(ProductData(
                    external_id=product["id"],
                    name=product.get("name", ""),
                    sku=product.get("metadata", {}).get("sku", ""),
                    price=price_amount,
                    channel="stripe",
                    image_url=product.get("images", [None])[0] if product.get("images") else None,
                    category=product.get("metadata", {}).get("category", ""),
                    status="active" if product.get("active") else "inactive",
                ))
            self._last_sync = datetime.now(timezone.utc)
            return products
        except Exception:
            return []

    async def get_product(self, product_id: str) -> ProductData | None:
        if not self._client:
            return None
        try:
            response = await self._client.get(f"/products/{product_id}")
            if response.status_code != 200:
                return None
            product = response.json()
            return ProductData(
                external_id=product["id"],
                name=product.get("name", ""),
                sku=product.get("metadata", {}).get("sku", ""),
                price=0,
                channel="stripe",
                status="active" if product.get("active") else "inactive",
            )
        except Exception:
            return None

    async def update_price(self, product_id: str, new_price: float) -> MCPToolResult:
        """Create a new price for the product (Stripe prices are immutable)."""
        start = time.monotonic()
        if not self._client:
            return self._make_result(False, error="Not connected", tool_name="update_price")

        try:
            # Create new price
            response = await self._client.post(
                "/prices",
                data={
                    "product": product_id,
                    "unit_amount": int(new_price * 100),
                    "currency": "usd",
                },
            )
            elapsed = (time.monotonic() - start) * 1000
            if response.status_code == 200:
                price_data = response.json()
                # Update product default price
                await self._client.post(
                    f"/products/{product_id}",
                    data={"default_price": price_data["id"]},
                )
                return self._make_result(
                    True,
                    data={
                        "product_id": product_id,
                        "new_price": new_price,
                        "price_id": price_data["id"],
                    },
                    tool_name="update_price",
                    execution_ms=elapsed,
                )
            return self._make_result(
                False,
                error=f"HTTP {response.status_code}: {response.text}",
                tool_name="update_price",
                execution_ms=elapsed,
            )
        except Exception as e:
            elapsed = (time.monotonic() - start) * 1000
            return self._make_result(False, error=str(e), tool_name="update_price", execution_ms=elapsed)

    async def get_inventory(self, product_id: str) -> int:
        """Stripe doesn't manage inventory — return 0."""
        return 0

    async def update_inventory(self, product_id: str, quantity: int) -> MCPToolResult:
        return self._make_result(
            False,
            error="Stripe does not manage inventory",
            tool_name="update_inventory",
        )

    async def get_orders(
        self,
        since: datetime | None = None,
        limit: int = 50,
    ) -> list[OrderData]:
        """Fetch payment intents as 'orders'."""
        if not self._client:
            return []
        try:
            params: dict[str, Any] = {"limit": limit}
            if since:
                params["created[gte]"] = int(since.timestamp())
            response = await self._client.get("/payment_intents", params=params)
            if response.status_code != 200:
                return []
            data = response.json()
            orders = []
            for pi in data.get("data", []):
                if pi.get("status") != "succeeded":
                    continue
                orders.append(OrderData(
                    external_id=pi["id"],
                    channel="stripe",
                    total=pi.get("amount", 0) / 100,
                    subtotal=pi.get("amount", 0) / 100,
                    currency=pi.get("currency", "usd").upper(),
                    status=pi.get("status", "pending"),
                    customer_email=pi.get("receipt_email"),
                    created_at=datetime.utcfromtimestamp(pi.get("created", 0)),
                ))
            return orders
        except Exception:
            return []

    async def get_analytics(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> dict[str, Any]:
        """Aggregate revenue analytics from Stripe."""
        if not self._client:
            return {"channel": "stripe", "error": "Not connected"}

        try:
            # Get balance transactions for the period
            response = await self._client.get(
                "/balance_transactions",
                params={
                    "created[gte]": int(start_date.timestamp()),
                    "created[lte]": int(end_date.timestamp()),
                    "limit": 100,
                    "type": "charge",
                },
            )
            if response.status_code != 200:
                return {"channel": "stripe", "error": f"HTTP {response.status_code}"}

            data = response.json()
            transactions = data.get("data", [])
            total_revenue = sum(t.get("amount", 0) for t in transactions) / 100
            total_fees = sum(t.get("fee", 0) for t in transactions) / 100
            net_revenue = sum(t.get("net", 0) for t in transactions) / 100

            return {
                "channel": "stripe",
                "period": {"start": start_date.isoformat(), "end": end_date.isoformat()},
                "total_revenue": round(total_revenue, 2),
                "total_fees": round(total_fees, 2),
                "net_revenue": round(net_revenue, 2),
                "total_transactions": len(transactions),
                "avg_transaction_value": round(total_revenue / len(transactions), 2) if transactions else 0,
            }
        except Exception as e:
            return {"channel": "stripe", "error": str(e)}

    async def get_balance(self) -> dict[str, Any]:
        """Get current Stripe balance."""
        if not self._client:
            return {"error": "Not connected"}
        try:
            response = await self._client.get("/balance")
            if response.status_code == 200:
                data = response.json()
                available = data.get("available", [])
                pending = data.get("pending", [])
                return {
                    "available": [
                        {"amount": b["amount"] / 100, "currency": b["currency"]}
                        for b in available
                    ],
                    "pending": [
                        {"amount": b["amount"] / 100, "currency": b["currency"]}
                        for b in pending
                    ],
                }
            return {"error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"error": str(e)}

    async def create_refund(self, payment_intent_id: str, amount: float | None = None) -> MCPToolResult:
        """Create a refund for a payment."""
        start = time.monotonic()
        if not self._client:
            return self._make_result(False, error="Not connected", tool_name="create_refund")

        try:
            data: dict[str, Any] = {"payment_intent": payment_intent_id}
            if amount is not None:
                data["amount"] = int(amount * 100)

            response = await self._client.post("/refunds", data=data)
            elapsed = (time.monotonic() - start) * 1000
            if response.status_code == 200:
                refund = response.json()
                return self._make_result(
                    True,
                    data={
                        "refund_id": refund["id"],
                        "amount": refund["amount"] / 100,
                        "status": refund["status"],
                    },
                    tool_name="create_refund",
                    execution_ms=elapsed,
                )
            return self._make_result(
                False,
                error=f"HTTP {response.status_code}",
                tool_name="create_refund",
                execution_ms=elapsed,
            )
        except Exception as e:
            elapsed = (time.monotonic() - start) * 1000
            return self._make_result(False, error=str(e), tool_name="create_refund", execution_ms=elapsed)
