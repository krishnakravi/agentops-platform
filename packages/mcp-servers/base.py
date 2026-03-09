"""Base MCP server interface for all marketplace integrations."""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ConnectionStatus(str, Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    RATE_LIMITED = "rate_limited"


class MCPToolResult(BaseModel):
    """Standard result from any MCP tool call."""
    success: bool
    data: Any = None
    error: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    provider: str = ""
    tool_name: str = ""
    execution_ms: float = 0.0


class ProductData(BaseModel):
    """Normalized product data across all marketplaces."""
    external_id: str
    name: str
    sku: str
    price: float
    compare_at_price: float | None = None
    currency: str = "USD"
    inventory_quantity: int = 0
    channel: str = ""
    url: str | None = None
    image_url: str | None = None
    category: str | None = None
    status: str = "active"
    last_synced: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class OrderData(BaseModel):
    """Normalized order data across all marketplaces."""
    external_id: str
    channel: str
    total: float
    subtotal: float
    tax: float = 0.0
    shipping: float = 0.0
    currency: str = "USD"
    status: str = "pending"
    items_count: int = 0
    customer_email: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CompetitorPrice(BaseModel):
    """Competitor pricing data."""
    product_name: str
    competitor_name: str
    price: float
    currency: str = "USD"
    url: str | None = None
    last_checked: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class BaseMCPServer(ABC):
    """Abstract base class for all MCP server integrations."""

    def __init__(self, api_key: str | None = None, config: dict[str, Any] | None = None):
        self.api_key = api_key
        self.config = config or {}
        self._status = ConnectionStatus.DISCONNECTED
        self._last_sync: datetime | None = None

    @property
    def provider_name(self) -> str:
        """Return the marketplace/provider name."""
        return self.__class__.__name__.replace("MCPServer", "").lower()

    @property
    def status(self) -> ConnectionStatus:
        return self._status

    @abstractmethod
    async def connect(self) -> bool:
        """Establish connection to the marketplace."""
        ...

    @abstractmethod
    async def disconnect(self) -> None:
        """Close the connection."""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the connection is alive."""
        ...

    @abstractmethod
    async def get_products(self, limit: int = 50, offset: int = 0) -> list[ProductData]:
        """Fetch products from the marketplace."""
        ...

    @abstractmethod
    async def get_product(self, product_id: str) -> ProductData | None:
        """Fetch a single product by ID."""
        ...

    @abstractmethod
    async def update_price(self, product_id: str, new_price: float) -> MCPToolResult:
        """Update a product's price on the marketplace."""
        ...

    @abstractmethod
    async def get_inventory(self, product_id: str) -> int:
        """Get current inventory for a product."""
        ...

    @abstractmethod
    async def update_inventory(self, product_id: str, quantity: int) -> MCPToolResult:
        """Update inventory quantity for a product."""
        ...

    @abstractmethod
    async def get_orders(
        self,
        since: datetime | None = None,
        limit: int = 50,
    ) -> list[OrderData]:
        """Fetch recent orders."""
        ...

    @abstractmethod
    async def get_analytics(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> dict[str, Any]:
        """Fetch analytics data for the given period."""
        ...

    def _make_result(
        self,
        success: bool,
        data: Any = None,
        error: str | None = None,
        tool_name: str = "",
        execution_ms: float = 0.0,
    ) -> MCPToolResult:
        return MCPToolResult(
            success=success,
            data=data,
            error=error,
            provider=self.provider_name,
            tool_name=tool_name,
            execution_ms=execution_ms,
        )
