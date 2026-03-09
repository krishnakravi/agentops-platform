"""Shared fixtures for agent tests."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
import respx

from ..config import AgentConfig, AutonomyLevel, GuardrailThresholds


@pytest.fixture
def agent_config() -> AgentConfig:
    """Minimal configuration for testing (no real API calls)."""
    return AgentConfig(
        anthropic_api_key="test-key-000",
        anthropic_api_base="https://api.anthropic.test",
        autonomy_level=AutonomyLevel.MEDIUM,
        guardrails=GuardrailThresholds(
            max_price_change_pct=15.0,
            medium_price_change_pct=5.0,
            max_bulk_products=10,
            circuit_breaker_failure_threshold=3,
            circuit_breaker_recovery_seconds=0.1,  # fast recovery for tests
            rate_limit_actions_per_hour=1000,
            rate_limit_burst=100,
        ),
    )


@pytest.fixture
def mock_anthropic(agent_config: AgentConfig):
    """Mock the Anthropic Messages API via respx."""
    with respx.mock(base_url=agent_config.anthropic_api_base) as router:
        yield router


def mock_model_response(router: respx.Router, response_text: str) -> None:
    """Configure the mocked Anthropic API to return *response_text*."""
    router.post("/v1/messages").respond(
        200,
        json={
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "content": [{"type": "text", "text": response_text}],
            "model": "claude-sonnet-4-6",
            "stop_reason": "end_turn",
            "usage": {"input_tokens": 100, "output_tokens": 50},
        },
    )


# ---------------------------------------------------------------------------
# Realistic mock data
# ---------------------------------------------------------------------------

MOCK_SHOPIFY_PRODUCTS = [
    {
        "id": 1001,
        "title": "Organic Cotton T-Shirt",
        "variants": [
            {"id": 2001, "price": "29.99", "sku": "OCT-BLK-M", "inventory_quantity": 150},
            {"id": 2002, "price": "29.99", "sku": "OCT-BLK-L", "inventory_quantity": 120},
        ],
    },
    {
        "id": 1002,
        "title": "Recycled Denim Jeans",
        "variants": [
            {"id": 2003, "price": "79.99", "sku": "RDJ-BLU-32", "inventory_quantity": 85},
        ],
    },
    {
        "id": 1003,
        "title": "Bamboo Socks 3-Pack",
        "variants": [
            {"id": 2004, "price": "14.99", "sku": "BS3-WHT-M", "inventory_quantity": 500},
        ],
    },
]

MOCK_INVENTORY_LEVELS = [
    {"inventory_item_id": 3001, "location_id": "loc_1", "available": 150},
    {"inventory_item_id": 3002, "location_id": "loc_1", "available": 120},
    {"inventory_item_id": 3003, "location_id": "loc_1", "available": 85},
    {"inventory_item_id": 3004, "location_id": "loc_1", "available": 500},
]

MOCK_AMAZON_INVENTORY = [
    {"sellerSku": "OCT-BLK-M", "asin": "B001ABC", "totalQuantity": 75, "fulfillableQuantity": 70},
    {"sellerSku": "RDJ-BLU-32", "asin": "B002DEF", "totalQuantity": 40, "fulfillableQuantity": 38},
]

MOCK_PRICING_RECOMMENDATIONS = json.dumps([
    {
        "product_id": "1001",
        "current_price": 29.99,
        "recommended_price": 31.49,
        "change_pct": 5.0,
        "reasoning": "Competitor average is $33.50; moderate increase improves margin without exceeding market price.",
    },
    {
        "product_id": "1002",
        "current_price": 79.99,
        "recommended_price": 77.99,
        "change_pct": -2.5,
        "reasoning": "Sales velocity has dropped 15% this week; small price reduction to stimulate demand.",
    },
])

MOCK_INVENTORY_ANALYSIS = json.dumps({
    "allocations": [
        {
            "product_id": "1001",
            "sku": "OCT-BLK-M",
            "total_stock": 225,
            "channel_allocations": {"shopify": 135, "amazon": 90},
            "reasoning": "Shopify has 60% of sales volume for this SKU.",
        },
    ],
    "low_stock_alerts": [
        {
            "product_id": "1002",
            "sku": "RDJ-BLU-32",
            "current_stock": 125,
            "daily_velocity": 22.0,
            "days_remaining": 5.7,
            "recommended_reorder_qty": 200,
        },
    ],
})

MOCK_ANALYTICS_RESPONSE = json.dumps({
    "summary": "Daily revenue is up 8% compared to last week. Strong performance in organic cotton category.",
    "key_metrics": {
        "total_revenue": 12450.00,
        "revenue_change_pct": 8.0,
        "total_orders": 156,
        "avg_order_value": 79.81,
        "top_products": ["Organic Cotton T-Shirt", "Bamboo Socks 3-Pack"],
        "underperforming_products": ["Recycled Denim Jeans"],
    },
    "anomalies": [
        {
            "type": "velocity_change",
            "severity": "warning",
            "description": "Recycled Denim Jeans sales velocity dropped 35% vs 7-day average.",
            "affected_products": ["1002"],
            "data_points": {"current_velocity": 14.3, "avg_velocity": 22.0},
        },
    ],
    "recommendations": [
        "Consider a promotional campaign for Recycled Denim Jeans to recover sales velocity.",
        "Increase Bamboo Socks inventory allocation to Shopify; it is outperforming on that channel.",
    ],
})
