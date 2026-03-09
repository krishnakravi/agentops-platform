"""Analytics response schemas."""

from pydantic import BaseModel


class KPIResponse(BaseModel):
    total_revenue: float
    total_orders: int
    average_order_value: float
    active_agents: int
    total_products: int
    connected_channels: int
    pending_actions: int
    alerts_count: int


class PnLResponse(BaseModel):
    period: str
    revenue: float
    cost: float
    gross_profit: float
    margin_pct: float


class ChannelBreakdown(BaseModel):
    channel_name: str
    channel_id: int
    revenue: float
    orders: int
    average_price: float
    inventory_total: int


class AgentROIResponse(BaseModel):
    agent_type: str
    actions_executed: int
    estimated_revenue_impact: float
    estimated_cost_savings: float
    approval_rate: float


class ConversionData(BaseModel):
    channel_name: str
    visitors: int
    add_to_cart: int
    checkout: int
    purchased: int
    conversion_rate: float


class DashboardOverview(BaseModel):
    kpis: KPIResponse
    recent_actions: list[dict]
    recent_alerts: list[dict]
    revenue_trend: list[dict]


class InventoryAlertResponse(BaseModel):
    product_id: int
    product_name: str
    channel_name: str
    quantity: int
    reorder_point: int
    alert_type: str  # "low_stock" or "overstock"


class IntegrationResponse(BaseModel):
    id: int
    provider: str
    status: str
    last_sync: str | None
    config_json: str | None

    model_config = {"from_attributes": True}


class IntegrationUpdateRequest(BaseModel):
    status: str | None = None
    config_json: str | None = None


class AutonomySettingsResponse(BaseModel):
    agents: list[dict]


class AutonomyUpdateRequest(BaseModel):
    agent_type: str
    autonomy_level: str
    max_price_change_pct: float | None = None
    max_daily_actions: int | None = None
