"""Merchant schemas."""

from datetime import datetime

from pydantic import BaseModel


class MerchantResponse(BaseModel):
    id: int
    name: str
    email: str
    plan: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
