"""Order routes — CRUD for real e-commerce orders."""

from decimal import Decimal

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select

from app.dependencies import CurrentUser, DBSession
from app.models.order import Order, OrderStatus
from app.schemas.order import OrderCreateRequest, OrderListResponse, OrderResponse

router = APIRouter()


@router.get("", response_model=OrderListResponse)
async def list_orders(
    user: CurrentUser,
    db: DBSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: str | None = None,
    channel_id: int | None = None,
):
    """List orders for the current merchant with pagination and optional filters."""
    query = select(Order).where(Order.merchant_id == user.merchant_id)

    if status:
        try:
            query = query.where(Order.status == OrderStatus(status))
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Invalid status '{status}'. "
                    f"Must be one of: {[s.value for s in OrderStatus]}"
                ),
            )
    if channel_id:
        query = query.where(Order.channel_id == channel_id)

    # Total count
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Paginated results
    query = query.order_by(Order.order_date.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    orders = result.scalars().all()

    return OrderListResponse(
        orders=[OrderResponse.model_validate(o) for o in orders],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(order_id: int, user: CurrentUser, db: DBSession):
    """Get a single order by ID."""
    result = await db.execute(
        select(Order).where(
            Order.id == order_id,
            Order.merchant_id == user.merchant_id,
        )
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return OrderResponse.model_validate(order)


@router.post("", response_model=OrderResponse, status_code=201)
async def create_order(body: OrderCreateRequest, user: CurrentUser, db: DBSession):
    """Create a new order (used by MCP sync or manual entry)."""
    try:
        order_status = OrderStatus(body.status)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Invalid status '{body.status}'. "
                f"Must be one of: {[s.value for s in OrderStatus]}"
            ),
        )

    # Server-side total validation: default to unit_price * quantity if not provided
    expected_total = Decimal(str(body.unit_price)) * body.quantity
    total = body.total if body.total is not None else float(expected_total)

    order = Order(
        merchant_id=user.merchant_id,
        channel_id=body.channel_id,
        product_id=body.product_id,
        external_order_id=body.external_order_id,
        quantity=body.quantity,
        unit_price=body.unit_price,
        total=total,
        status=order_status,
        currency=body.currency,
        customer_email=body.customer_email,
    )
    db.add(order)
    await db.flush()
    await db.commit()
    await db.refresh(order)
    return OrderResponse.model_validate(order)
