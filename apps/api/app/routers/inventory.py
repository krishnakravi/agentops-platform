"""Inventory management routes."""

from fastapi import APIRouter

from app.dependencies import CurrentUser, DBSession
from app.schemas.analytics import InventoryAlertResponse
from app.services import inventory_service

router = APIRouter()


@router.get("")
async def get_inventory(user: CurrentUser, db: DBSession):
    return await inventory_service.get_inventory_grid(db, user.merchant_id)


@router.get("/alerts", response_model=list[InventoryAlertResponse])
async def get_inventory_alerts(user: CurrentUser, db: DBSession):
    return await inventory_service.get_inventory_alerts(db, user.merchant_id)


@router.put("/{inventory_id}/allocate")
async def allocate_inventory(
    inventory_id: int,
    user: CurrentUser,
    db: DBSession,
    quantity: int = 1,
):
    return await inventory_service.allocate_inventory(
        db, user.merchant_id, inventory_id, quantity
    )
