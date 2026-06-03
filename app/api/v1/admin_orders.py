import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.modules.inventory.service import InventoryService
from app.modules.orders.repository import OrderRepository
from app.modules.orders.schemas import (
    AdminOrderListResponse,
    AdminOrderResponse,
    OrderStatusUpdateRequest,
)
from app.modules.orders.service import (
    OrderAdminError,
    OrderService,
    build_admin_order_response,
)
from app.modules.products.repository import ProductRepository
from app.modules.users.models import User
from app.services.email import EmailService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/admin/orders",
    tags=["admin-orders"],
    dependencies=[Depends(require_admin)],
)


def get_order_service(db: AsyncSession = Depends(get_db)) -> OrderService:
    return OrderService(
        db=db,
        order_repository=OrderRepository(db),
        product_repository=ProductRepository(db),
        inventory_service=InventoryService(db),
    )


@router.get("", response_model=AdminOrderListResponse)
async def list_admin_orders(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(default=None, max_length=30),
    payment_status: str | None = Query(default=None, max_length=30),
    search: str | None = Query(default=None, max_length=255),
    service: OrderService = Depends(get_order_service),
    _: User = Depends(require_admin),
) -> AdminOrderListResponse:
    orders, total = await service.list_admin_orders(
        page=page,
        page_size=page_size,
        status=status,
        payment_status=payment_status,
        search=search,
    )

    return AdminOrderListResponse(
        items=[build_admin_order_response(order) for order in orders],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{order_id}", response_model=AdminOrderResponse)
async def get_admin_order(
    order_id: UUID,
    service: OrderService = Depends(get_order_service),
    _: User = Depends(require_admin),
) -> AdminOrderResponse:
    try:
        order = await service.get_admin_order(order_id)
        return build_admin_order_response(order)
    except OrderAdminError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail={"code": error.code, "message": error.message},
        ) from error


@router.patch("/{order_id}/status", response_model=AdminOrderResponse)
async def update_admin_order_status(
    order_id: UUID,
    request: OrderStatusUpdateRequest,
    db: AsyncSession = Depends(get_db),
    service: OrderService = Depends(get_order_service),
    _: User = Depends(require_admin),
) -> AdminOrderResponse:
    try:
        existing_order = await service.get_admin_order(order_id)
        previous_status = existing_order.order_status
        order = await service.update_order_status(order_id, request.status)
        await db.commit()

        if order.order_status != previous_status:
            try:
                await EmailService().send_order_status_update(order)
            except Exception:
                logger.exception(
                    "Failed to send order status email for %s",
                    order.order_number,
                )

        return build_admin_order_response(order)
    except OrderAdminError as error:
        await db.rollback()
        raise HTTPException(
            status_code=error.status_code,
            detail={"code": error.code, "message": error.message},
        ) from error
