"""Merchant / tenant model."""

import enum

from sqlalchemy import Enum, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class PlanType(str, enum.Enum):
    FREE = "free"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class Merchant(TimestampMixin, Base):
    __tablename__ = "merchants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    plan: Mapped[PlanType] = mapped_column(
        Enum(PlanType, name="plan_type"), default=PlanType.FREE, nullable=False
    )

    # Relationships
    users = relationship("User", back_populates="merchant", cascade="all, delete-orphan")
    products = relationship("Product", back_populates="merchant", cascade="all, delete-orphan")
    channels = relationship("Channel", back_populates="merchant", cascade="all, delete-orphan")
    agent_configs = relationship(
        "AgentConfig", back_populates="merchant", cascade="all, delete-orphan"
    )
    agent_actions = relationship(
        "AgentAction", back_populates="merchant", cascade="all, delete-orphan"
    )
    alerts = relationship("Alert", back_populates="merchant", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="merchant", cascade="all, delete-orphan")
    integrations = relationship(
        "Integration", back_populates="merchant", cascade="all, delete-orphan"
    )
