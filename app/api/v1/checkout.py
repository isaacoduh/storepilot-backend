from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.checkout.schemas import (
    CheckoutPreviewResponse,
    CheckoutRequest,
    CheckoutResponse,
    StripeCheckoutSessionRequest,
    StripeCheckoutSessionResponse,
)
from app.modules.checkout.service import CheckoutError, CheckoutService
from app.modules.coupons.repository import CouponRepository
from app.modules.inventory.service import InventoryService
from app.modules.orders.repository import OrderRepository
from app.modules.products.repository import ProductRepository
from app.modules.store_settings.repository import StoreSettingsRepository
from app.modules.payments.repository import PaymentRepository
from app.modules.payments.service import PaymentError, PaymentService
from app.services.email import EmailService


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

def get_payment_service(db: AsyncSession = Depends(get_db)) -> PaymentService:
    return PaymentService(
        db=db,
        order_repository=OrderRepository(db),
        product_repository=ProductRepository(db),
        payment_repository=PaymentRepository(db),
        inventory_service=InventoryService(db),
        email_service=EmailService(),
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


@router.post("/stripe-session", response_model=StripeCheckoutSessionResponse)
async def create_stripe_checkout_session(
    request: StripeCheckoutSessionRequest,
    service: PaymentService = Depends(get_payment_service)
) -> StripeCheckoutSessionResponse:
    try:
        result = await service.create_checkout_session(request.order_id)
        return StripeCheckoutSessionResponse(**result)
    except PaymentError as error:
        raise HTTPException(status_code=error.status_code, detail={"code": error.code, "message": error.message}) from error
