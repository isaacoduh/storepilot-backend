from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.modules.dashboard.repository import DashboardRepository
from app.modules.dashboard.schemas import AdminDashboardResponse
from app.modules.users.models import User

router = APIRouter(
    prefix="/admin/dashboard",
    tags=["admin-dashboard"],
    dependencies=[Depends(require_admin)],
)


@router.get("", response_model=AdminDashboardResponse)
async def get_admin_dashboard(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> AdminDashboardResponse:
    repository = DashboardRepository(db)

    return AdminDashboardResponse(
        total_revenue=await repository.total_revenue(),
        paid_order_count=await repository.count_paid_orders(),
        pending_order_count=await repository.count_pending_orders(),
        cancelled_order_count=await repository.count_cancelled_orders(),
        low_stock_product_count=await repository.count_low_stock_products(),
        active_product_count=await repository.count_active_products(),
        recent_orders=await repository.recent_orders(),
        top_products=await repository.top_products(),
    )
