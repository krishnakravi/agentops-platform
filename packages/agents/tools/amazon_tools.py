"""Amazon SP-API tool wrappers for marketplace operations."""

from __future__ import annotations

from typing import Any

import httpx
import structlog

logger = structlog.get_logger()


class AmazonTools:
    """Wrapper around the Amazon Selling Partner API.

    Covers pricing, inventory, and catalog operations.
    """

    def __init__(
        self,
        marketplace_id: str,
        refresh_token: str,
        client_id: str = "",
        client_secret: str = "",
        endpoint: str = "https://sellingpartnerapi-na.amazon.com",
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._marketplace_id = marketplace_id
        self._endpoint = endpoint
        self._refresh_token = refresh_token
        self._access_token: str | None = None
        self._client = http_client or httpx.AsyncClient(
            base_url=endpoint,
            timeout=httpx.Timeout(20.0),
        )

    def _auth_headers(self) -> dict[str, str]:
        return {
            "x-amz-access-token": self._access_token or "",
            "Content-Type": "application/json",
        }

    async def get_competitive_pricing(
        self, asin_list: list[str]
    ) -> list[dict[str, Any]]:
        """Fetch competitive pricing for a list of ASINs."""
        resp = await self._client.get(
            "/products/pricing/v0/competitivePrice",
            params={
                "MarketplaceId": self._marketplace_id,
                "Asins": ",".join(asin_list),
                "ItemType": "Asin",
            },
            headers=self._auth_headers(),
        )
        resp.raise_for_status()
        return resp.json().get("payload", [])

    async def get_my_pricing(
        self, sku_list: list[str]
    ) -> list[dict[str, Any]]:
        """Fetch current seller pricing for SKUs."""
        resp = await self._client.get(
            "/products/pricing/v0/price",
            params={
                "MarketplaceId": self._marketplace_id,
                "Skus": ",".join(sku_list),
                "ItemType": "Sku",
            },
            headers=self._auth_headers(),
        )
        resp.raise_for_status()
        return resp.json().get("payload", [])

    async def update_listing_price(
        self, seller_sku: str, price: float, currency: str = "USD"
    ) -> dict[str, Any]:
        """Submit a price update feed for a single SKU."""
        feed_content = {
            "header": {"sellerId": "", "version": "2.0"},
            "messages": [
                {
                    "messageId": 1,
                    "sku": seller_sku,
                    "operationType": "PATCH",
                    "body": {
                        "patches": [
                            {
                                "op": "replace",
                                "path": "/attributes/purchasable_offer",
                                "value": [
                                    {
                                        "marketplace_id": self._marketplace_id,
                                        "currency": currency,
                                        "our_price": [{"schedule": [{"value_with_tax": price}]}],
                                    }
                                ],
                            }
                        ]
                    },
                }
            ],
        }
        resp = await self._client.post(
            "/listings/2021-08-01/items",
            json=feed_content,
            headers=self._auth_headers(),
        )
        resp.raise_for_status()
        logger.info(
            "amazon_price_updated", sku=seller_sku, price=price, currency=currency
        )
        return resp.json()

    async def get_inventory_summaries(
        self, sku_list: list[str] | None = None
    ) -> list[dict[str, Any]]:
        """Fetch FBA inventory summaries."""
        params: dict[str, Any] = {
            "granularityType": "Marketplace",
            "granularityId": self._marketplace_id,
            "marketplaceIds": self._marketplace_id,
        }
        if sku_list:
            params["sellerSkus"] = ",".join(sku_list)
        resp = await self._client.get(
            "/fba/inventory/v1/summaries",
            params=params,
            headers=self._auth_headers(),
        )
        resp.raise_for_status()
        return resp.json().get("payload", {}).get("inventorySummaries", [])

    async def get_order_metrics(
        self, interval: str, granularity: str = "Day"
    ) -> list[dict[str, Any]]:
        """Fetch order metrics for analytics."""
        resp = await self._client.get(
            "/sales/v1/orderMetrics",
            params={
                "marketplaceIds": self._marketplace_id,
                "interval": interval,
                "granularity": granularity,
            },
            headers=self._auth_headers(),
        )
        resp.raise_for_status()
        return resp.json().get("payload", [])

    async def close(self) -> None:
        if not self._client.is_closed:
            await self._client.aclose()
