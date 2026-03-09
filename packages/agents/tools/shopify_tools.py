"""Shopify MCP tool wrappers for product, inventory, and order management."""

from __future__ import annotations

from typing import Any

import httpx
import structlog

logger = structlog.get_logger()


class ShopifyTools:
    """Wrapper around the Shopify Admin API.

    In production this would go through the Shopify MCP server; here we
    wrap the REST/GraphQL endpoints directly via httpx.
    """

    def __init__(
        self,
        shop_domain: str,
        access_token: str,
        api_version: str = "2024-01",
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._shop = shop_domain
        self._base_url = f"https://{shop_domain}/admin/api/{api_version}"
        self._headers = {
            "X-Shopify-Access-Token": access_token,
            "Content-Type": "application/json",
        }
        self._client = http_client or httpx.AsyncClient(
            headers=self._headers,
            timeout=httpx.Timeout(15.0),
        )

    async def get_products(self, limit: int = 50) -> list[dict[str, Any]]:
        """Fetch products from Shopify."""
        resp = await self._client.get(
            f"{self._base_url}/products.json", params={"limit": limit}
        )
        resp.raise_for_status()
        return resp.json().get("products", [])

    async def get_product(self, product_id: str) -> dict[str, Any]:
        resp = await self._client.get(
            f"{self._base_url}/products/{product_id}.json"
        )
        resp.raise_for_status()
        return resp.json().get("product", {})

    async def update_product_price(
        self, variant_id: str, new_price: float
    ) -> dict[str, Any]:
        """Update the price of a product variant."""
        resp = await self._client.put(
            f"{self._base_url}/variants/{variant_id}.json",
            json={"variant": {"id": variant_id, "price": str(new_price)}},
        )
        resp.raise_for_status()
        logger.info(
            "shopify_price_updated",
            variant_id=variant_id,
            new_price=new_price,
        )
        return resp.json().get("variant", {})

    async def get_inventory_levels(
        self, location_id: str, limit: int = 50
    ) -> list[dict[str, Any]]:
        resp = await self._client.get(
            f"{self._base_url}/inventory_levels.json",
            params={"location_ids": location_id, "limit": limit},
        )
        resp.raise_for_status()
        return resp.json().get("inventory_levels", [])

    async def set_inventory_level(
        self, inventory_item_id: str, location_id: str, available: int
    ) -> dict[str, Any]:
        resp = await self._client.post(
            f"{self._base_url}/inventory_levels/set.json",
            json={
                "location_id": location_id,
                "inventory_item_id": inventory_item_id,
                "available": available,
            },
        )
        resp.raise_for_status()
        logger.info(
            "shopify_inventory_set",
            item_id=inventory_item_id,
            available=available,
        )
        return resp.json().get("inventory_level", {})

    async def get_orders(
        self, status: str = "any", limit: int = 50
    ) -> list[dict[str, Any]]:
        resp = await self._client.get(
            f"{self._base_url}/orders.json",
            params={"status": status, "limit": limit},
        )
        resp.raise_for_status()
        return resp.json().get("orders", [])

    async def close(self) -> None:
        if not self._client.is_closed:
            await self._client.aclose()
