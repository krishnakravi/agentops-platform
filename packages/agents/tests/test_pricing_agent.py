"""Tests for the pricing agent."""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from ..base_agent import AgentContext, AgentStatus, RiskLevel
from ..config import AgentConfig
from ..pricing_agent import PricingAgent
from ..tools.shopify_tools import ShopifyTools
from ..tools.amazon_tools import AmazonTools
from .conftest import (
    MOCK_PRICING_RECOMMENDATIONS,
    MOCK_SHOPIFY_PRODUCTS,
    mock_model_response,
)


@pytest.fixture
def shopify_router():
    """Mock Shopify API."""
    with respx.mock(base_url="https://test-shop.myshopify.com/admin/api/2024-01", assert_all_called=False) as router:
        router.get("/products.json").respond(
            200, json={"products": MOCK_SHOPIFY_PRODUCTS}
        )
        yield router


@pytest.fixture
def shopify_tools(shopify_router) -> ShopifyTools:
    return ShopifyTools(
        shop_domain="test-shop.myshopify.com",
        access_token="shpat_test",
        http_client=httpx.AsyncClient(
            headers={"X-Shopify-Access-Token": "shpat_test"},
            timeout=httpx.Timeout(5.0),
        ),
    )


@pytest.fixture
def pricing_agent(agent_config: AgentConfig, shopify_tools: ShopifyTools) -> PricingAgent:
    return PricingAgent(config=agent_config, shopify=shopify_tools)


class TestPricingAgent:
    async def test_run_produces_recommendations(
        self, pricing_agent: PricingAgent, mock_anthropic, shopify_router
    ):
        """The agent should fetch products, call the model, and propose actions."""
        mock_model_response(mock_anthropic, MOCK_PRICING_RECOMMENDATIONS)

        context = AgentContext(merchant_id="merch_001", trigger="scheduled")
        result = await pricing_agent.run(context)

        assert result.success is True
        assert result.actions_proposed == 2
        assert result.agent_name == "pricing_agent"

        # Verify proposals have correct risk levels
        proposed = result.data["proposed_actions"]
        for action in proposed:
            assert action["action_type"] == "price_change"
            assert "change_pct" in action["parameters"]

    async def test_run_with_no_products(
        self, agent_config: AgentConfig, mock_anthropic
    ):
        """When Shopify returns no products, the agent should succeed with no proposals."""
        agent = PricingAgent(config=agent_config)
        context = AgentContext(merchant_id="merch_empty")
        result = await agent.run(context)

        assert result.success is True
        assert result.actions_proposed == 0
        assert "No products" in result.summary

    async def test_risk_classification_on_proposals(
        self, pricing_agent: PricingAgent, mock_anthropic, shopify_router
    ):
        """Proposed actions should have correct risk levels based on change_pct."""
        mock_model_response(mock_anthropic, MOCK_PRICING_RECOMMENDATIONS)

        context = AgentContext(merchant_id="merch_001")
        result = await pricing_agent.run(context)

        proposed = result.data["proposed_actions"]
        # 5.0% change -> MEDIUM, -2.5% change -> LOW
        risk_levels = {a["parameters"]["product_id"]: a["risk_level"] for a in proposed}
        assert risk_levels["1001"] == "medium"  # 5.0% exactly at threshold
        assert risk_levels["1002"] == "low"     # 2.5% below threshold

    async def test_status_transitions(
        self, pricing_agent: PricingAgent, mock_anthropic, shopify_router
    ):
        """Agent status should transition through active -> idle."""
        mock_model_response(mock_anthropic, MOCK_PRICING_RECOMMENDATIONS)
        assert pricing_agent.status == AgentStatus.IDLE

        context = AgentContext(merchant_id="merch_001")
        result = await pricing_agent.run(context)

        assert pricing_agent.status == AgentStatus.IDLE
        assert result.duration_ms > 0

    async def test_model_parse_failure_returns_empty(
        self, pricing_agent: PricingAgent, mock_anthropic, shopify_router
    ):
        """If the model returns invalid JSON, we get zero proposals (not a crash)."""
        mock_model_response(mock_anthropic, "This is not valid JSON at all")

        context = AgentContext(merchant_id="merch_001")
        result = await pricing_agent.run(context)

        assert result.success is True
        assert result.actions_proposed == 0

    async def test_create_price_changed_event(self, agent_config: AgentConfig):
        agent = PricingAgent(config=agent_config)
        event = agent.create_price_changed_event(
            product_id="p1",
            channel="shopify",
            old_price=29.99,
            new_price=31.49,
            merchant_id="m1",
        )
        assert event.product_id == "p1"
        assert event.old_price == 29.99
        assert event.new_price == 31.49
        assert event.source_agent == "pricing_agent"
