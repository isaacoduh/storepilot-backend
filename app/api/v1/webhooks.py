from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.inventory.service import InventoryService
from app.modules.orders.repository import OrderRepository
from app.modules.payments.repository import PaymentRepository
from app.modules.payments.service import (
    PaymentError,
    PaymentService,
    StripeWebhookVerificationError,
)
from app.modules.products.repository import ProductRepository
from app.services.email import EmailService

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

def get_payment_service(db: AsyncSession = Depends(get_db)) -> PaymentService:
    return PaymentService(
        db=db,
        order_repository=OrderRepository(db),
        product_repository=ProductRepository(db),
        payment_repository=PaymentRepository(db),
        inventory_service=InventoryService(db),
        email_service=EmailService(),
    )


@router.post("/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(default=None, alias="Stripe-Signature"),
    service: PaymentService = Depends(get_payment_service),
) -> dict[str, bool]:
    if stripe_signature is None:
        raise HTTPException(status_code=400, detail="Missing Stripe signature.")

    payload = await request.body()

    try:
        return await service.handle_stripe_webhook(
            payload=payload,
            signature_header=stripe_signature,
        )
    except StripeWebhookVerificationError as error:
        raise HTTPException(status_code=400, detail="Invalid Stripe signature.") from error
    except PaymentError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail={
                "code": error.code,
                "message": error.message,
            },
        ) from error
