"""Dashboard routes - KPIs, overview."""

from fastapi import APIRouter

from app.dependencies import CurrentUser, DBSession
from app.schemas.analytics import DashboardOverview, KPIResponse
from app.services import dashboard_service

router = APIRouter()


@router.get("/overview", response_model=DashboardOverview)
async def get_overview(user: CurrentUser, db: DBSession):
    return await dashboard_service.get_dashboard_overview(db, user.merchant_id)


@router.get("/kpis", response_model=KPIResponse)
async def get_kpis(user: CurrentUser, db: DBSession):
    return await dashboard_service.get_kpis(db, user.merchant_id)
