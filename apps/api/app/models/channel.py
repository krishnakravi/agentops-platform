"""Sales channel model."""

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class ChannelName(str, enum.Enum):
    SHOPIFY = "shopify"
    AMAZON = "amazon"
    EBAY = "ebay"


class ChannelStatus(str, enum.Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"


class Channel(Base):
    __tablename__ = "channels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    merchant_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[ChannelName] = mapped_column(
        Enum(ChannelName, name="channel_name"), nullable=False
    )
    status: Mapped[ChannelStatus] = mapped_column(
        Enum(ChannelStatus, name="channel_status"),
        default=ChannelStatus.CONNECTED,
        nullable=False,
    )
    config_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    merchant = relationship("Merchant", back_populates="channels")
    price_history = relationship("PriceHistory", back_populates="channel")
    inventory_items = relationship("Inventory", back_populates="channel")
    orders = relationship("Order", back_populates="channel")
