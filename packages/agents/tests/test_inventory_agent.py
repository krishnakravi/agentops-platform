"""Tests for the inventory agent."""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from ..base_agent import AgentContext, RiskLevel
from ..config import AgentConfig
from ..inventory_agent import InventoryAgent
from ..tools.shopify_tools import ShopifyTools
from ..tools.amazon_tools import AmazonTools
from .conftest import (
    MOCK_AMAZON_INVENTORY,
    MOCK_INVENTORY_ANALYSIS,
    MOCK_INVENTORY_LEVELS,
    mock_model_response,
)


@pytest.fixture
def shopify_inventory_router():
    with respx.mock(base_url="https://test-shop.myshopify.com/admin/api/2024-01", assert_all_called=False) as router:
        router.get("/inventory_levels.json").respond(
            200, json={"inventory_levels": MOCK_INVENTORY_LEVELS}
        )
        yield router


@pytest.fixture
def amazon_router():
    with respx.mock(base_url="https://sellingpartnerapi-na.amazon.com", assert_all_called=False) as router:
        router.get("/fba/inventory/v1/summaries").respond(
            200,
            json={"payload": {"inventorySummaries": MOCK_AMAZON_INVENTORY}},
        )
        yield router


@pytest.fixture
def shopify_tools_inv(shopify_inventory_router) -> ShopifyTools:
    return ShopifyTools(
        shop_domain="test-shop.myshopify.com",
        access_token="shpat_test",
        http_client=httpx.AsyncClient(timeout=httpx.Timeout(5.0)),
    )


@pytest.fixture
def amazon_tools(amazon_router) -> AmazonTools:
    return AmazonTools(
        marketplace_id="ATVPDKIKX0DER",
        refresh_token="test-refresh",
        http_client=httpx.AsyncClient(timeout=httpx.Timeout(5.0)),
    )


@pytest.fixture
def inventory_agent(
    agent_config: AgentConfig,
    shopify_tools_inv: ShopifyTools,
    amazon_tools: AmazonTools,
) -> InventoryAgent:
    return InventoryAgent(
        config=agent_config,
        shopify=shopify_tools_inv,
        amazon=amazon_tools,
    )


class TestInventoryAgent:
    async def test_run_produces_allocations_and_alerts(
        self,
        inventory_agent: InventoryAgent,
        mock_anthropic,
        shopify_inventory_router,
        amazon_router,
    ):
        """Agent should produce allocation proposals and low-stock alerts."""
        mock_model_response(mock_anthropic, MOCK_INVENTORY_ANALYSIS)

        context = AgentContext(
            merchant_id="merch_001",
            trigger="scheduled",
            payload={"shopify_location_id": "loc_1"},
        )
        result = await inventory_agent.run(context)

        assert result.success is True
        assert result.actions_proposed == 2  # 1 allocation + 1 alert
        assert "1 allocations" in result.summary
        assert "1 reorder alerts" in result.summary

    async def test_allocation_risk_is_medium(
        self,
        inventory_agent: InventoryAgent,
        mock_anthropic,
        shopify_inventory_router,
        amazon_router,
    ):
        """Inventory reallocations should be classified as MEDIUM risk."""
        mock_model_response(mock_anthropic, MOCK_INVENTORY_ANALYSIS)

        context = AgentContext(
            merchant_id="merch_001",
            payload={"shopify_location_id": "loc_1"},
        )
        result = await inventory_agent.run(context)

        proposed = result.data["proposed_actions"]
        allocations = [a for a in proposed if a["action_type"] == "inventory_reallocation"]
        assert len(allocations) == 1
        assert allocations[0]["risk_level"] == "medium"

    async def test_reorder_alert_risk_is_low(
        self,
        inventory_agent: InventoryAgent,
        mock_anthropic,
        shopify_inventory_router,
        amazon_router,
    ):
        """Reorder alerts should be LOW risk."""
        mock_model_response(mock_anthropic, MOCK_INVENTORY_ANALYSIS)

        context = AgentContext(
            merchant_id="merch_001",
            payload={"shopify_location_id": "loc_1"},
        )
        result = await inventory_agent.run(context)

        proposed = result.data["proposed_actions"]
        alerts = [a for a in proposed if a["action_type"] == "reorder_alert"]
        assert len(alerts) == 1
        assert alerts[0]["risk_level"] == "low"

    async def test_no_inventory_data(self, agent_config: AgentConfig, mock_anthropic):
        """When no inventory sources are configured, agent reports empty."""
        agent = InventoryAgent(config=agent_config)
        context = AgentContext(merchant_id="merch_empty")
        result = await agent.run(context)

        assert result.success is True
        assert result.actions_proposed == 0

    async def test_low_stock_alert_event(self, agent_config: AgentConfig):
        agent = InventoryAgent(config=agent_config)
        event = agent.create_low_stock_alert("SKU-123", 2.5, "m1")
        assert event.severity == "critical"
        assert "SKU-123" in event.title

        event_warning = agent.create_low_stock_alert("SKU-456", 5.0, "m1")
        assert event_warning.severity == "warning"
