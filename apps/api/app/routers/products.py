"""Product CRUD and price history routes."""

import math

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import CurrentUser, DBSession
from app.models.channel import Channel
from app.models.inventory import Inventory
from app.models.product import Product
from app.schemas.common import PaginatedResponse
from app.schemas.product import (
    InventorySnapshotResponse,
    PriceHistoryResponse,
    PriceUpdateRequest,
    ProductDetailResponse,
    ProductResponse,
)
from app.services import pricing_service

router = APIRouter()


@router.get("", response_model=PaginatedResponse[ProductResponse])
async def list_products(
    user: CurrentUser,
    db: DBSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    category: str | None = None,
    search: str | None = None,
):
    query = select(Product).where(Product.merchant_id == user.merchant_id)
    if category:
        query = query.where(Product.category == category)
    if search:
        safe_search = search.replace("%", r"\%").replace("_", r"\_")
        query = query.where(Product.name.ilike(f"%{safe_search}%"))

    # Count
    count_q = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_q)
    total = total_result.scalar() or 0

    # Fetch page
    query = query.order_by(Product.name).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    items = [ProductResponse.model_validate(p) for p in result.scalars().all()]

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if page_size > 0 else 0,
    )


@router.get("/{product_id}", response_model=ProductDetailResponse)
async def get_product(product_id: int, user: CurrentUser, db: DBSession):
    result = await db.execute(
        select(Product).where(
            and_(Product.id == product_id, Product.merchant_id == user.merchant_id)
        )
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    # Price history
    price_history = await pricing_service.get_price_history(
        db, user.merchant_id, product_id, page_size=20
    )

    # Inventory snapshot
    inv_result = await db.execute(
        select(Inventory, Channel.name)
        .join(Channel, Inventory.channel_id == Channel.id)
        .where(Inventory.product_id == product_id)
    )
    inventory = [
        InventorySnapshotResponse(
            channel_id=inv.channel_id,
            channel_name=cn.value if cn else None,
            quantity=inv.quantity,
            reserved=inv.reserved,
            available=inv.quantity - inv.reserved,
        )
        for inv, cn in inv_result.all()
    ]

    margin = product.current_price - product.base_cost
    margin_pct = (margin / product.current_price * 100) if product.current_price > 0 else 0.0

    return ProductDetailResponse(
        id=product.id,
        merchant_id=product.merchant_id,
        name=product.name,
        sku=product.sku,
        description=product.description,
        base_cost=product.base_cost,
        current_price=product.current_price,
        category=product.category,
        image_url=product.image_url,
        created_at=product.created_at,
        margin=round(margin, 2),
        margin_pct=round(margin_pct, 1),
        price_history=price_history,
        inventory=inventory,
    )


@router.get("/{product_id}/price-history", response_model=list[PriceHistoryResponse])
async def get_price_history(
    product_id: int,
    user: CurrentUser,
    db: DBSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
):
    return await pricing_service.get_price_history(
        db, user.merchant_id, product_id, page, page_size
    )


@router.post("/{product_id}/price", response_model=PriceHistoryResponse, status_code=201)
async def update_price(product_id: int, data: PriceUpdateRequest, user: CurrentUser, db: DBSession):
    return await pricing_service.update_product_price(db, user.merchant_id, product_id, data)
