"""Price optimization logic and price history management."""

from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.channel import Channel
from app.models.price_history import DecidedBy, PriceHistory
from app.models.product import Product
from app.schemas.product import PriceHistoryResponse, PriceUpdateRequest


async def get_price_history(
    db: AsyncSession,
    merchant_id: int,
    product_id: int,
    page: int = 1,
    page_size: int = 50,
) -> list[PriceHistoryResponse]:
    # Verify product belongs to merchant
    product_result = await db.execute(
        select(Product).where(
            and_(Product.id == product_id, Product.merchant_id == merchant_id)
        )
    )
    product = product_result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    result = await db.execute(
        select(PriceHistory, Channel.name)
        .join(Channel, PriceHistory.channel_id == Channel.id)
        .where(PriceHistory.product_id == product_id)
        .order_by(PriceHistory.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = result.all()

    return [
        PriceHistoryResponse(
            id=ph.id,
            product_id=ph.product_id,
            channel_id=ph.channel_id,
            channel_name=channel_name.value if channel_name else None,
            old_price=ph.old_price,
            new_price=ph.new_price,
            reason=ph.reason,
            decided_by=ph.decided_by.value,
            created_at=ph.created_at,
        )
        for ph, channel_name in rows
    ]


async def update_product_price(
    db: AsyncSession,
    merchant_id: int,
    product_id: int,
    data: PriceUpdateRequest,
) -> PriceHistoryResponse:
    # Verify product belongs to merchant
    product_result = await db.execute(
        select(Product).where(
            and_(Product.id == product_id, Product.merchant_id == merchant_id)
        )
    )
    product = product_result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    # Verify channel belongs to merchant
    channel_result = await db.execute(
        select(Channel).where(
            and_(Channel.id == data.channel_id, Channel.merchant_id == merchant_id)
        )
    )
    channel = channel_result.scalar_one_or_none()
    if not channel:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Channel not found.")

    old_price = product.current_price

    # Create price history record
    price_history = PriceHistory(
        product_id=product_id,
        channel_id=data.channel_id,
        old_price=old_price,
        new_price=data.new_price,
        reason=data.reason,
        decided_by=DecidedBy.HUMAN,
    )
    db.add(price_history)

    # Update product current price
    product.current_price = data.new_price
    await db.flush()

    return PriceHistoryResponse(
        id=price_history.id,
        product_id=product_id,
        channel_id=data.channel_id,
        channel_name=channel.name.value,
        old_price=old_price,
        new_price=data.new_price,
        reason=data.reason,
        decided_by=DecidedBy.HUMAN.value,
        created_at=price_history.created_at or datetime.now(timezone.utc),
    )
