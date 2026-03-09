"""Dashboard service - aggregates KPIs and overview data."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent_action import ActionStatus, AgentAction
from app.models.agent_config import AgentConfig
from app.models.alert import Alert
from app.models.channel import Channel, ChannelStatus
from app.models.inventory import Inventory
from app.models.price_history import PriceHistory
from app.models.product import Product
from app.schemas.analytics import DashboardOverview, KPIResponse


async def get_kpis(db: AsyncSession, merchant_id: int) -> KPIResponse:
    # Total products
    products_result = await db.execute(
        select(func.count(Product.id)).where(Product.merchant_id == merchant_id)
    )
    total_products = products_result.scalar() or 0

    # Estimate revenue from price history (sum of new_price entries in last 30 days)
    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    revenue_result = await db.execute(
        select(func.sum(PriceHistory.new_price)).where(
            and_(
                PriceHistory.product_id.in_(
                    select(Product.id).where(Product.merchant_id == merchant_id)
                ),
                PriceHistory.created_at >= thirty_days_ago,
            )
        )
    )
    total_revenue = revenue_result.scalar() or 0.0

    # Count price history entries as proxy for orders
    orders_result = await db.execute(
        select(func.count(PriceHistory.id)).where(
            and_(
                PriceHistory.product_id.in_(
                    select(Product.id).where(Product.merchant_id == merchant_id)
                ),
                PriceHistory.created_at >= thirty_days_ago,
            )
        )
    )
    total_orders = orders_result.scalar() or 0
    aov = total_revenue / total_orders if total_orders > 0 else 0.0

    # Active agents
    agents_result = await db.execute(
        select(func.count(AgentConfig.id)).where(
            and_(AgentConfig.merchant_id == merchant_id, AgentConfig.enabled.is_(True))
        )
    )
    active_agents = agents_result.scalar() or 0

    # Connected channels
    channels_result = await db.execute(
        select(func.count(Channel.id)).where(
            and_(
                Channel.merchant_id == merchant_id,
                Channel.status == ChannelStatus.CONNECTED,
            )
        )
    )
    connected_channels = channels_result.scalar() or 0

    # Pending actions
    pending_result = await db.execute(
        select(func.count(AgentAction.id)).where(
            and_(
                AgentAction.merchant_id == merchant_id,
                AgentAction.status == ActionStatus.PROPOSED,
            )
        )
    )
    pending_actions = pending_result.scalar() or 0

    # Unacknowledged alerts
    alerts_result = await db.execute(
        select(func.count(Alert.id)).where(
            and_(Alert.merchant_id == merchant_id, Alert.acknowledged.is_(False))
        )
    )
    alerts_count = alerts_result.scalar() or 0

    return KPIResponse(
        total_revenue=round(total_revenue, 2),
        total_orders=total_orders,
        average_order_value=round(aov, 2),
        active_agents=active_agents,
        total_products=total_products,
        connected_channels=connected_channels,
        pending_actions=pending_actions,
        alerts_count=alerts_count,
    )


async def get_dashboard_overview(db: AsyncSession, merchant_id: int) -> DashboardOverview:
    kpis = await get_kpis(db, merchant_id)

    # Recent actions
    actions_result = await db.execute(
        select(AgentAction)
        .where(AgentAction.merchant_id == merchant_id)
        .order_by(AgentAction.created_at.desc())
        .limit(10)
    )
    recent_actions = [
        {
            "id": a.id,
            "agent_type": a.agent_type.value,
            "action_type": a.action_type,
            "description": a.description,
            "risk_level": a.risk_level.value,
            "status": a.status.value,
            "created_at": a.created_at.isoformat(),
        }
        for a in actions_result.scalars().all()
    ]

    # Recent alerts
    alerts_result = await db.execute(
        select(Alert)
        .where(Alert.merchant_id == merchant_id)
        .order_by(Alert.created_at.desc())
        .limit(10)
    )
    recent_alerts = [
        {
            "id": a.id,
            "type": a.type.value,
            "severity": a.severity.value,
            "title": a.title,
            "message": a.message,
            "acknowledged": a.acknowledged,
            "created_at": a.created_at.isoformat(),
        }
        for a in alerts_result.scalars().all()
    ]

    # Revenue trend (last 7 days, simulated from price history)
    revenue_trend = []
    for i in range(6, -1, -1):
        day = datetime.now(timezone.utc) - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        result = await db.execute(
            select(func.sum(PriceHistory.new_price)).where(
                and_(
                    PriceHistory.product_id.in_(
                        select(Product.id).where(Product.merchant_id == merchant_id)
                    ),
                    PriceHistory.created_at >= day_start,
                    PriceHistory.created_at < day_end,
                )
            )
        )
        daily_rev = result.scalar() or 0.0
        revenue_trend.append({
            "date": day_start.strftime("%Y-%m-%d"),
            "revenue": round(daily_rev, 2),
        })

    return DashboardOverview(
        kpis=kpis,
        recent_actions=recent_actions,
        recent_alerts=recent_alerts,
        revenue_trend=revenue_trend,
    )
