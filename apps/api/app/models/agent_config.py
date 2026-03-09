"""Agent configuration per merchant model."""

import enum

from sqlalchemy import Boolean, Enum, Float, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.agent_action import AgentType
from app.models.base import Base, TimestampMixin


class AutonomyLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class AgentConfig(TimestampMixin, Base):
    __tablename__ = "agent_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    merchant_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    agent_type: Mapped[AgentType] = mapped_column(
        Enum(AgentType, name="agent_type"), nullable=False
    )
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    autonomy_level: Mapped[AutonomyLevel] = mapped_column(
        Enum(AutonomyLevel, name="autonomy_level"), default=AutonomyLevel.LOW, nullable=False
    )
    max_price_change_pct: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    max_daily_actions: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    config_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    merchant = relationship("Merchant", back_populates="agent_configs")
