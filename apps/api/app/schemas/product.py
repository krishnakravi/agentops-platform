"""Product schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class ProductResponse(BaseModel):
    id: int
    merchant_id: int
    name: str
    sku: str
    description: str | None
    base_cost: float
    current_price: float
    category: str
    image_url: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ProductDetailResponse(ProductResponse):
    margin: float
    margin_pct: float
    price_history: list["PriceHistoryResponse"] = []
    inventory: list["InventorySnapshotResponse"] = []


class PriceHistoryResponse(BaseModel):
    id: int
    product_id: int
    channel_id: int
    channel_name: str | None = None
    old_price: float
    new_price: float
    reason: str
    decided_by: str
    created_at: datetime

    model_config = {"from_attributes": True}


class PriceUpdateRequest(BaseModel):
    new_price: float = Field(gt=0)
    channel_id: int
    reason: str = Field(default="Manual price override", max_length=500)


class InventorySnapshotResponse(BaseModel):
    channel_id: int
    channel_name: str | None = None
    quantity: int
    reserved: int
    available: int

    model_config = {"from_attributes": True}
