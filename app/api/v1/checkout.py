from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.checkout.schemas import (
    CheckoutPreviewResponse,
    CheckoutRequest,
    CheckoutResponse,
)
from app.modules.checkout.service import CheckoutError, CheckoutService
from app.modules.coupons.repository import CouponRepository
from app.modules.inventory.service import InventoryService
from app.modules.orders.repository import OrderRepository
from app.modules.products.repository import ProductRepository
from app.modules.store_settings.repository import StoreSettingsRepository

router = APIRouter(prefix="/checkout", tags=["checkout"])


def get_checkout_service(db: AsyncSession = Depends(get_db)) -> CheckoutService:
    return CheckoutService(
        db=db,
        product_repository=ProductRepository(db),
        coupon_repository=CouponRepository(db),
        order_repository=OrderRepository(db),
        store_settings_repository=StoreSettingsRepository(db),
        inventory_service=InventoryService(db),
    )


@router.post("", response_model=CheckoutResponse)
async def create_checkout(
    request: CheckoutRequest,
    service: CheckoutService = Depends(get_checkout_service),
) -> CheckoutResponse:
    try:
        return await service.checkout(request)
    except CheckoutError as error:
        detail: dict[str, object] = {
            "code": error.code,
            "message": error.message,
        }

        if error.product_id is not None:
            detail["product_id"] = str(error.product_id)

        raise HTTPException(status_code=error.status_code, detail=detail) from error


@router.post("/preview", response_model=CheckoutPreviewResponse)
async def preview_checkout(
    request: CheckoutRequest,
    service: CheckoutService = Depends(get_checkout_service),
) -> CheckoutPreviewResponse:
    try:
        return await service.preview(request)
    except CheckoutError as error:
        detail: dict[str, object] = {
            "code": error.code,
            "message": error.message,
        }

        if error.product_id is not None:
            detail["product_id"] = str(error.product_id)

        raise HTTPException(status_code=error.status_code, detail=detail) from error