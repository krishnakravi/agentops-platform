"""Order response and request schemas."""

from datetime import datetime

from pydantic import BaseModel


class OrderResponse(BaseModel):
    id: int
    merchant_id: int
    channel_id: int | None
    product_id: int | None
    external_order_id: str | None
    quantity: int
    unit_price: float
    total: float
    status: str
    currency: str
    customer_email: str | None
    order_date: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class OrderListResponse(BaseModel):
    orders: list[OrderResponse]
    total: int
    page: int
    page_size: int


class OrderCreateRequest(BaseModel):
    channel_id: int | None = None
    product_id: int | None = None
    external_order_id: str | None = None
    quantity: int = 1
    unit_price: float
    total: float | None = None
    status: str = "confirmed"
    currency: str = "USD"
    customer_email: str | None = None
