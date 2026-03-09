"""Amazon Seller Central MCP Server integration.

Connects to Amazon SP-API for product, inventory, order management,
and competitive pricing data.
"""

import time
from datetime import datetime, timezone
from typing import Any

import httpx

from .base import (
    BaseMCPServer,
    CompetitorPrice,
    ConnectionStatus,
    MCPToolResult,
    OrderData,
    ProductData,
)


class AmazonMCPServer(BaseMCPServer):
    """Amazon Seller Central SP-API integration."""

    SP_API_BASE = "https://sellingpartnerapi-na.amazon.com"

    def __init__(
        self,
        seller_id: str = "",
        marketplace_id: str = "ATVPDKIKX0DER",  # US marketplace
        api_key: str | None = None,
        refresh_token: str | None = None,
        config: dict[str, Any] | None = None,
    ):
        super().__init__(api_key=api_key, config=config)
        self.seller_id = seller_id or (config.get("seller_id", "") if config else "")
        self.marketplace_id = marketplace_id
        self.refresh_token = refresh_token or (config.get("refresh_token") if config else None)
        self._client: httpx.AsyncClient | None = None
        self._access_token: str | None = None

    async def _get_access_token(self) -> str | None:
        """Exchange refresh token for access token via LWA."""
        if not self.refresh_token:
            return None
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.amazon.com/auth/o2/token",
                    data={
                        "grant_type": "refresh_token",
                        "refresh_token": self.refresh_token,
                        "client_id": self.config.get("client_id", ""),
                        "client_secret": self.config.get("client_secret", ""),
                    },
                )
                if response.status_code == 200:
                    data = response.json()
                    return data.get("access_token")
        except Exception:
            pass
        return None

    async def connect(self) -> bool:
        try:
            self._access_token = await self._get_access_token()
            self._client = httpx.AsyncClient(
                base_url=self.SP_API_BASE,
                headers={
                    "x-amz-access-token": self._access_token or "",
                    "Content-Type": "application/json",
                },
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
            response = await self._client.get("/sellers/v1/marketplaceParticipations")
            return response.status_code == 200
        except Exception:
            return False

    async def get_products(self, limit: int = 50, offset: int = 0) -> list[ProductData]:
        if not self._client:
            return []
        try:
            response = await self._client.get(
                "/listings/2021-08-01/items",
                params={
                    "sellerId": self.seller_id,
                    "marketplaceIds": self.marketplace_id,
                    "pageSize": limit,
                },
            )
            if response.status_code != 200:
                return []
            data = response.json()
            products = []
            for item in data.get("items", []):
                attrs = item.get("attributes", {})
                products.append(ProductData(
                    external_id=item.get("asin", ""),
                    name=attrs.get("item_name", [{}])[0].get("value", "") if attrs.get("item_name") else "",
                    sku=item.get("sku", ""),
                    price=float(attrs.get("purchasable_offer", [{}])[0].get("our_price", [{}])[0].get("schedule", [{}])[0].get("value_with_tax", 0)) if attrs.get("purchasable_offer") else 0,
                    inventory_quantity=0,  # Fetched separately via FBA inventory
                    channel="amazon",
                    category=attrs.get("product_type", ""),
                    status="active",
                ))
            self._last_sync = datetime.now(timezone.utc)
            return products
        except Exception:
            return []

    async def get_product(self, product_id: str) -> ProductData | None:
        if not self._client:
            return None
        try:
            response = await self._client.get(
                f"/catalog/2022-04-01/items/{product_id}",
                params={
                    "marketplaceIds": self.marketplace_id,
                    "includedData": "summaries,attributes,dimensions,images",
                },
            )
            if response.status_code != 200:
                return None
            data = response.json()
            summaries = data.get("summaries", [{}])[0]
            return ProductData(
                external_id=data.get("asin", product_id),
                name=summaries.get("itemName", ""),
                sku="",
                price=0,
                channel="amazon",
                category=summaries.get("productType", ""),
                status="active",
            )
        except Exception:
            return None

    async def update_price(self, product_id: str, new_price: float) -> MCPToolResult:
        start = time.monotonic()
        if not self._client:
            return self._make_result(False, error="Not connected", tool_name="update_price")

        try:
            response = await self._client.patch(
                f"/listings/2021-08-01/items/{self.seller_id}/{product_id}",
                params={"marketplaceIds": self.marketplace_id},
                json={
                    "productType": "PRODUCT",
                    "patches": [
                        {
                            "op": "replace",
                            "path": "/attributes/purchasable_offer",
                            "value": [
                                {
                                    "marketplace_id": self.marketplace_id,
                                    "currency": "USD",
                                    "our_price": [{"schedule": [{"value_with_tax": new_price}]}],
                                }
                            ],
                        }
                    ],
                },
            )
            elapsed = (time.monotonic() - start) * 1000
            if response.status_code in (200, 202):
                return self._make_result(
                    True,
                    data={"product_id": product_id, "new_price": new_price},
                    tool_name="update_price",
                    execution_ms=elapsed,
                )
            return self._make_result(
                False,
                error=f"HTTP {response.status_code}",
                tool_name="update_price",
                execution_ms=elapsed,
            )
        except Exception as e:
            elapsed = (time.monotonic() - start) * 1000
            return self._make_result(False, error=str(e), tool_name="update_price", execution_ms=elapsed)

    async def get_inventory(self, product_id: str) -> int:
        if not self._client:
            return 0
        try:
            response = await self._client.get(
                "/fba/inventory/v1/summaries",
                params={
                    "sellerSkus": product_id,
                    "marketplaceIds": self.marketplace_id,
                    "granularityType": "Marketplace",
                    "granularityId": self.marketplace_id,
                },
            )
            if response.status_code != 200:
                return 0
            data = response.json()
            summaries = data.get("inventorySummaries", [])
            if summaries:
                return summaries[0].get("totalQuantity", 0)
            return 0
        except Exception:
            return 0

    async def update_inventory(self, product_id: str, quantity: int) -> MCPToolResult:
        start = time.monotonic()
        if not self._client:
            return self._make_result(False, error="Not connected", tool_name="update_inventory")

        try:
            response = await self._client.put(
                f"/feeds/2021-06-30/feeds",
                json={
                    "feedType": "POST_INVENTORY_AVAILABILITY_DATA",
                    "marketplaceIds": [self.marketplace_id],
                },
            )
            elapsed = (time.monotonic() - start) * 1000
            return self._make_result(
                True,
                data={"product_id": product_id, "quantity": quantity, "note": "Feed submitted"},
                tool_name="update_inventory",
                execution_ms=elapsed,
            )
        except Exception as e:
            elapsed = (time.monotonic() - start) * 1000
            return self._make_result(False, error=str(e), tool_name="update_inventory", execution_ms=elapsed)

    async def get_orders(
        self,
        since: datetime | None = None,
        limit: int = 50,
    ) -> list[OrderData]:
        if not self._client:
            return []
        try:
            params: dict[str, Any] = {
                "MarketplaceIds": self.marketplace_id,
                "MaxResultsPerPage": limit,
            }
            if since:
                params["CreatedAfter"] = since.isoformat()
            response = await self._client.get("/orders/v0/orders", params=params)
            if response.status_code != 200:
                return []
            data = response.json()
            orders = []
            for order in data.get("payload", {}).get("Orders", []):
                total = order.get("OrderTotal", {})
                orders.append(OrderData(
                    external_id=order.get("AmazonOrderId", ""),
                    channel="amazon",
                    total=float(total.get("Amount", 0)),
                    subtotal=float(total.get("Amount", 0)),
                    currency=total.get("CurrencyCode", "USD"),
                    status=order.get("OrderStatus", "Pending").lower(),
                    customer_email=order.get("BuyerInfo", {}).get("BuyerEmail"),
                    created_at=datetime.fromisoformat(
                        order.get("PurchaseDate", datetime.now(timezone.utc).isoformat()).replace("Z", "+00:00")
                    ),
                ))
            return orders
        except Exception:
            return []

    async def get_competitive_pricing(self, asin: str) -> list[CompetitorPrice]:
        """Fetch competitive pricing for a product (Amazon-specific)."""
        if not self._client:
            return []
        try:
            response = await self._client.get(
                f"/products/pricing/v0/competitivePrice",
                params={"MarketplaceId": self.marketplace_id, "Asins": asin, "ItemType": "Asin"},
            )
            if response.status_code != 200:
                return []
            data = response.json()
            prices = []
            for product in data.get("payload", []):
                for comp_price in product.get("Product", {}).get("CompetitivePricing", {}).get("CompetitivePrices", []):
                    landed = comp_price.get("Price", {}).get("LandedPrice", {})
                    prices.append(CompetitorPrice(
                        product_name=asin,
                        competitor_name=comp_price.get("belongsToRequester", "Other Seller"),
                        price=float(landed.get("Amount", 0)),
                        currency=landed.get("CurrencyCode", "USD"),
                    ))
            return prices
        except Exception:
            return []

    async def get_analytics(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> dict[str, Any]:
        orders = await self.get_orders(since=start_date, limit=250)
        filtered = [o for o in orders if o.created_at <= end_date]

        total_revenue = sum(o.total for o in filtered)
        total_orders = len(filtered)
        avg_order_value = total_revenue / total_orders if total_orders > 0 else 0

        return {
            "channel": "amazon",
            "period": {"start": start_date.isoformat(), "end": end_date.isoformat()},
            "total_revenue": round(total_revenue, 2),
            "total_orders": total_orders,
            "avg_order_value": round(avg_order_value, 2),
        }
