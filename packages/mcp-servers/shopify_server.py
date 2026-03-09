"""Shopify MCP Server integration.

Connects to Shopify Admin API via GraphQL for product, inventory,
order management, and analytics.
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


class ShopifyMCPServer(BaseMCPServer):
    """Shopify Admin API integration via MCP protocol."""

    GRAPHQL_API_VERSION = "2025-01"

    def __init__(
        self,
        shop_domain: str = "",
        api_key: str | None = None,
        access_token: str | None = None,
        config: dict[str, Any] | None = None,
    ):
        super().__init__(api_key=api_key, config=config)
        self.shop_domain = shop_domain or config.get("shop_domain", "") if config else ""
        self.access_token = access_token or (config.get("access_token") if config else None)
        self._client: httpx.AsyncClient | None = None

    @property
    def _base_url(self) -> str:
        return f"https://{self.shop_domain}/admin/api/{self.GRAPHQL_API_VERSION}"

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "X-Shopify-Access-Token": self.access_token or "",
        }

    async def connect(self) -> bool:
        try:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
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
            response = await self._client.post(
                "/graphql.json",
                json={"query": "{ shop { name } }"},
            )
            return response.status_code == 200
        except Exception:
            return False

    async def get_products(self, limit: int = 50, offset: int = 0) -> list[ProductData]:
        if not self._client:
            return []

        query = """
        query GetProducts($first: Int!, $after: String) {
            products(first: $first, after: $after) {
                edges {
                    node {
                        id
                        title
                        variants(first: 1) {
                            edges {
                                node {
                                    sku
                                    price
                                    compareAtPrice
                                    inventoryQuantity
                                }
                            }
                        }
                        featuredImage { url }
                        productType
                        status
                        onlineStoreUrl
                    }
                }
            }
        }
        """
        try:
            response = await self._client.post(
                "/graphql.json",
                json={"query": query, "variables": {"first": limit}},
            )
            data = response.json()
            products = []
            for edge in data.get("data", {}).get("products", {}).get("edges", []):
                node = edge["node"]
                variant = node["variants"]["edges"][0]["node"] if node["variants"]["edges"] else {}
                products.append(ProductData(
                    external_id=node["id"],
                    name=node["title"],
                    sku=variant.get("sku", ""),
                    price=float(variant.get("price", 0)),
                    compare_at_price=float(variant["compareAtPrice"]) if variant.get("compareAtPrice") else None,
                    inventory_quantity=variant.get("inventoryQuantity", 0),
                    channel="shopify",
                    url=node.get("onlineStoreUrl"),
                    image_url=node.get("featuredImage", {}).get("url") if node.get("featuredImage") else None,
                    category=node.get("productType", ""),
                    status=node.get("status", "active").lower(),
                ))
            self._last_sync = datetime.now(timezone.utc)
            return products
        except Exception as e:
            return []

    async def get_product(self, product_id: str) -> ProductData | None:
        if not self._client:
            return None

        query = """
        query GetProduct($id: ID!) {
            product(id: $id) {
                id
                title
                variants(first: 1) {
                    edges {
                        node {
                            sku
                            price
                            compareAtPrice
                            inventoryQuantity
                        }
                    }
                }
                featuredImage { url }
                productType
                status
            }
        }
        """
        try:
            response = await self._client.post(
                "/graphql.json",
                json={"query": query, "variables": {"id": product_id}},
            )
            data = response.json()
            node = data.get("data", {}).get("product")
            if not node:
                return None
            variant = node["variants"]["edges"][0]["node"] if node["variants"]["edges"] else {}
            return ProductData(
                external_id=node["id"],
                name=node["title"],
                sku=variant.get("sku", ""),
                price=float(variant.get("price", 0)),
                compare_at_price=float(variant["compareAtPrice"]) if variant.get("compareAtPrice") else None,
                inventory_quantity=variant.get("inventoryQuantity", 0),
                channel="shopify",
                image_url=node.get("featuredImage", {}).get("url") if node.get("featuredImage") else None,
                category=node.get("productType", ""),
                status=node.get("status", "active").lower(),
            )
        except Exception:
            return None

    async def update_price(self, product_id: str, new_price: float) -> MCPToolResult:
        start = time.monotonic()
        if not self._client:
            return self._make_result(False, error="Not connected", tool_name="update_price")

        mutation = """
        mutation UpdateProductVariantPrice($input: ProductVariantInput!) {
            productVariantUpdate(input: $input) {
                productVariant { id price }
                userErrors { field message }
            }
        }
        """
        try:
            response = await self._client.post(
                "/graphql.json",
                json={
                    "query": mutation,
                    "variables": {"input": {"id": product_id, "price": str(new_price)}},
                },
            )
            elapsed = (time.monotonic() - start) * 1000
            data = response.json()
            errors = data.get("data", {}).get("productVariantUpdate", {}).get("userErrors", [])
            if errors:
                return self._make_result(
                    False,
                    error=errors[0].get("message", "Unknown error"),
                    tool_name="update_price",
                    execution_ms=elapsed,
                )
            return self._make_result(
                True,
                data={"product_id": product_id, "new_price": new_price},
                tool_name="update_price",
                execution_ms=elapsed,
            )
        except Exception as e:
            elapsed = (time.monotonic() - start) * 1000
            return self._make_result(
                False, error=str(e), tool_name="update_price", execution_ms=elapsed
            )

    async def get_inventory(self, product_id: str) -> int:
        product = await self.get_product(product_id)
        return product.inventory_quantity if product else 0

    async def update_inventory(self, product_id: str, quantity: int) -> MCPToolResult:
        start = time.monotonic()
        if not self._client:
            return self._make_result(False, error="Not connected", tool_name="update_inventory")

        mutation = """
        mutation InventoryAdjustQuantities($input: InventoryAdjustQuantitiesInput!) {
            inventoryAdjustQuantities(input: $input) {
                userErrors { field message }
                inventoryAdjustmentGroup { reason }
            }
        }
        """
        try:
            response = await self._client.post(
                "/graphql.json",
                json={
                    "query": mutation,
                    "variables": {
                        "input": {
                            "reason": "correction",
                            "name": "available",
                            "changes": [
                                {
                                    "inventoryItemId": product_id,
                                    "delta": quantity,
                                }
                            ],
                        }
                    },
                },
            )
            elapsed = (time.monotonic() - start) * 1000
            return self._make_result(
                True,
                data={"product_id": product_id, "quantity_delta": quantity},
                tool_name="update_inventory",
                execution_ms=elapsed,
            )
        except Exception as e:
            elapsed = (time.monotonic() - start) * 1000
            return self._make_result(
                False, error=str(e), tool_name="update_inventory", execution_ms=elapsed
            )

    async def get_orders(
        self,
        since: datetime | None = None,
        limit: int = 50,
    ) -> list[OrderData]:
        if not self._client:
            return []

        query_filter = ""
        if since:
            query_filter = f', query: "created_at:>{since.isoformat()}"'

        query = f"""
        query GetOrders($first: Int!) {{
            orders(first: $first{query_filter}, sortKey: CREATED_AT, reverse: true) {{
                edges {{
                    node {{
                        id
                        totalPriceSet {{ shopMoney {{ amount currencyCode }} }}
                        subtotalPriceSet {{ shopMoney {{ amount }} }}
                        totalTaxSet {{ shopMoney {{ amount }} }}
                        totalShippingPriceSet {{ shopMoney {{ amount }} }}
                        displayFinancialStatus
                        lineItems(first: 1) {{ edges {{ node {{ quantity }} }} }}
                        email
                        createdAt
                    }}
                }}
            }}
        }}
        """
        try:
            response = await self._client.post(
                "/graphql.json",
                json={"query": query, "variables": {"first": limit}},
            )
            data = response.json()
            orders = []
            for edge in data.get("data", {}).get("orders", {}).get("edges", []):
                node = edge["node"]
                total_money = node.get("totalPriceSet", {}).get("shopMoney", {})
                orders.append(OrderData(
                    external_id=node["id"],
                    channel="shopify",
                    total=float(total_money.get("amount", 0)),
                    subtotal=float(node.get("subtotalPriceSet", {}).get("shopMoney", {}).get("amount", 0)),
                    tax=float(node.get("totalTaxSet", {}).get("shopMoney", {}).get("amount", 0)),
                    shipping=float(node.get("totalShippingPriceSet", {}).get("shopMoney", {}).get("amount", 0)),
                    currency=total_money.get("currencyCode", "USD"),
                    status=node.get("displayFinancialStatus", "pending").lower(),
                    customer_email=node.get("email"),
                    created_at=datetime.fromisoformat(node["createdAt"].replace("Z", "+00:00")),
                ))
            return orders
        except Exception:
            return []

    async def get_analytics(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> dict[str, Any]:
        """Aggregate analytics from Shopify orders and products."""
        orders = await self.get_orders(since=start_date, limit=250)
        filtered = [o for o in orders if o.created_at <= end_date]

        total_revenue = sum(o.total for o in filtered)
        total_orders = len(filtered)
        avg_order_value = total_revenue / total_orders if total_orders > 0 else 0

        return {
            "channel": "shopify",
            "period": {"start": start_date.isoformat(), "end": end_date.isoformat()},
            "total_revenue": round(total_revenue, 2),
            "total_orders": total_orders,
            "avg_order_value": round(avg_order_value, 2),
        }
