from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.modules.inventory.repository import InventoryRepository
from app.modules.inventory.schemas import (
    InventoryAdjustmentRequest,
    InventoryMovementListResponse,
    InventoryMovementResponse,
    LowStockProductListResponse,
)
from app.modules.inventory.service import InventoryAdminError, InventoryService
from app.modules.products.repository import ProductRepository
from app.modules.products.schemas import ProductResponse
from app.modules.users.models import User

router = APIRouter(
    prefix="/admin/inventory",
    tags=["admin-inventory"],
    dependencies=[Depends(require_admin)],
)


@router.get("/movements", response_model=InventoryMovementListResponse)
async def list_inventory_movements(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    product_id: UUID | None = Query(default=None),
    movement_type: str | None = Query(default=None, max_length=50),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> InventoryMovementListResponse:
    items, total = await InventoryRepository(db).list_movements(
        page=page,
        page_size=page_size,
        product_id=product_id,
        movement_type=movement_type,
    )

    return InventoryMovementListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/low-stock", response_model=LowStockProductListResponse)
async def list_low_stock_products(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> LowStockProductListResponse:
    products, total = await InventoryRepository(db).list_low_stock_products(
        page=page,
        page_size=page_size,
    )

    return LowStockProductListResponse(
        items=[ProductResponse.model_validate(product) for product in products],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/adjustments", response_model=InventoryMovementResponse, status_code=201)
async def create_inventory_adjustment(
    request: InventoryAdjustmentRequest,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
) -> InventoryMovementResponse:
    product_repository = ProductRepository(db)
    inventory_service = InventoryService(db)

    try:
        product = await product_repository.get_product_by_id_for_update(request.product_id)

        if product is None:
            raise InventoryAdminError(404, "product_not_found", "Product not found.")

        movement = await inventory_service.adjust_stock(
            product=product,
            quantity_delta=request.quantity_delta,
            reason=request.reason,
        )

        await db.commit()

        return InventoryMovementResponse(
            id=movement.id,
            product_id=movement.product_id,
            product_name=product.name,
            product_sku=product.sku,
            order_id=movement.order_id,
            movement_type=movement.movement_type,
            quantity_delta=movement.quantity_delta,
            stock_after=movement.stock_after,
            reason=movement.reason,
            created_at=movement.created_at,
        )
    except InventoryAdminError as error:
        await db.rollback()
        raise HTTPException(
            status_code=error.status_code,
            detail={"code": error.code, "message": error.message},
        ) from error
