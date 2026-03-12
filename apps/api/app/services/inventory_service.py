"""Inventory allocation and management logic."""

from fastapi import HTTPException, status
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.channel import Channel
from app.models.inventory import Inventory
from app.models.product import Product
from app.schemas.analytics import InventoryAlertResponse


async def get_inventory_grid(
    db: AsyncSession, merchant_id: int
) -> list[dict]:
    """Return inventory for all products across all channels."""
    result = await db.execute(
        select(Inventory, Product.name, Product.sku, Channel.name.label("channel_name"))
        .join(Product, Inventory.product_id == Product.id)
        .join(Channel, Inventory.channel_id == Channel.id)
        .where(Product.merchant_id == merchant_id)
        .order_by(Product.name, Channel.name)
    )
    rows = result.all()

    return [
        {
            "id": inv.id,
            "product_id": inv.product_id,
            "product_name": product_name,
            "product_sku": product_sku,
            "channel_id": inv.channel_id,
            "channel_name": (
                channel_name.value
                if hasattr(channel_name, "value")
                else str(channel_name)
            ),
            "quantity": inv.quantity,
            "reserved": inv.reserved,
            "available": inv.quantity - inv.reserved,
            "reorder_point": inv.reorder_point,
            "last_synced": inv.last_synced.isoformat() if inv.last_synced else None,
        }
        for inv, product_name, product_sku, channel_name in rows
    ]


async def get_inventory_alerts(
    db: AsyncSession, merchant_id: int
) -> list[InventoryAlertResponse]:
    """Return low stock and overstock alerts."""
    result = await db.execute(
        select(Inventory, Product.name, Channel.name.label("channel_name"))
        .join(Product, Inventory.product_id == Product.id)
        .join(Channel, Inventory.channel_id == Channel.id)
        .where(Product.merchant_id == merchant_id)
    )
    rows = result.all()

    alerts = []
    for inv, product_name, channel_name in rows:
        cn = channel_name.value if hasattr(channel_name, "value") else str(channel_name)
        available = inv.quantity - inv.reserved
        if available <= inv.reorder_point:
            alerts.append(
                InventoryAlertResponse(
                    product_id=inv.product_id,
                    product_name=product_name,
                    channel_name=cn,
                    quantity=available,
                    reorder_point=inv.reorder_point,
                    alert_type="low_stock",
                )
            )
        elif available > inv.reorder_point * 10:
            alerts.append(
                InventoryAlertResponse(
                    product_id=inv.product_id,
                    product_name=product_name,
                    channel_name=cn,
                    quantity=available,
                    reorder_point=inv.reorder_point,
                    alert_type="overstock",
                )
            )

    return alerts


async def allocate_inventory(
    db: AsyncSession, merchant_id: int, inventory_id: int, quantity: int
) -> dict:
    """Manually allocate (reserve) inventory."""
    result = await db.execute(
        select(Inventory)
        .join(Product, Inventory.product_id == Product.id)
        .where(
            and_(
                Inventory.id == inventory_id,
                Product.merchant_id == merchant_id,
            )
        )
    )
    inv = result.scalar_one_or_none()
    if not inv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Inventory record not found."
        )

    available = inv.quantity - inv.reserved
    if quantity > available:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot allocate {quantity} units. Only {available} available.",
        )

    inv.reserved += quantity
    await db.flush()

    return {
        "id": inv.id,
        "product_id": inv.product_id,
        "channel_id": inv.channel_id,
        "quantity": inv.quantity,
        "reserved": inv.reserved,
        "available": inv.quantity - inv.reserved,
    }
