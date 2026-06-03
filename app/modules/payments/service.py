from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID

import anyio
import stripe
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.inventory.service import InventoryService
from app.modules.orders.models import Order
from app.modules.orders.repository import OrderRepository
from app.modules.payments.repository import PaymentRepository
from app.modules.payments.utils import (
    build_return_url,
    build_stripe_line_items,
    string_or_none,
)
from app.modules.products.repository import ProductRepository
from app.services.email import EmailService

logger = logging.getLogger(__name__)

@dataclass
class PaymentError(Exception):
    status_code: int
    code: str
    message: str


class StripeWebhookVerificationError(Exception):
    pass

class PaymentService:
    def __init__(
        self,
        *,
        db: AsyncSession,
        order_repository: OrderRepository,
        product_repository: ProductRepository,
        payment_repository: PaymentRepository,
        inventory_service: InventoryService,
        email_service: EmailService | None = None,
    ):
        self.db = db
        self.order_repository = order_repository
        self.product_repository = product_repository
        self.payment_repository = payment_repository
        self.inventory_service = inventory_service
        self.email_service = email_service or EmailService()
    
    
    async def create_checkout_session(self, order_id: UUID) -> dict[str, str]:
        self._require_stripe_secret_key()


        async with self.db.begin():
            order = await self.order_repository.get_order_by_id_for_update(order_id)

            if order is None:
                raise PaymentError(404, "order_not_found", "Order not found.")
            
            self._validate_order_can_create_session(order)

            if (
                order.payment_status == "unpaid"
                and order.order_status == "pending"
                and order.stripe_checkout_session_id is not None
            ):
                raise PaymentError(
                    409,
                    "duplicate_checkout_session",
                    "A Stripe Checkout Session already exists for this unpaid order.",
                )

            line_items = build_stripe_line_items(order)
            
            if not line_items:
                raise PaymentError(
                    400,
                    "stripe_line_items_empty",
                    "Stripe checkout requires at least one payable line item."
                )
            
            success_url = build_return_url(settings.stripe_success_url, order)
            cancel_url = build_return_url(settings.stripe_cancel_url, order)
            expires_at = int(
                (
                    datetime.now(UTC) + timedelta(minutes=settings.stripe_checkout_expires_minutes)
                ).timestamp()
            )

            stripe.api_key = settings.stripe_secret_key

            session = await anyio.to_thread.run_sync(
                lambda: stripe.checkout.Session.create(
                    mode="payment",
                    line_items=line_items,
                    customer_email=order.customer_email,
                    success_url=success_url,
                    cancel_url=cancel_url,
                    expires_at=expires_at,
                    metadata={
                        "order_id": str(order.id),
                        "order_number": order.order_number
                    },
                    payment_intent_data={
                        "metadata": {
                            "order_id": str(order.id),
                            "order_number": order.order_number
                        }
                    },
                )
            )

            if session.url is None:
                raise PaymentError(502, "stripe_checkout_url_missing", "Stripe did not return a checkout URL.")
            
            order.stripe_checkout_session_id = session.id
            await self.db.flush()

            return {
                "checkout_url": session.url,
                "stripe_checkout_session_id": session.id
            }
    
    async def handle_stripe_webhook(
        self,
        *,
        payload: bytes,
        signature_header: str        
    ) -> dict[str, bool]:
        self._require_stripe_webhook_secret()

        try:
            event = stripe.Webhook.construct_event(
                payload,
                signature_header,
                settings.stripe_webhook_secret
            )
        except (ValueError, stripe.error.SignatureVerificationError) as error:
            raise StripeWebhookVerificationError from error
        
        event_payload = event.to_dict_recursive()
        event_id = event_payload["id"]
        event_type = event_payload["type"]

        completed_order: Order | None = None

        async with self.db.begin():
            stored_event = await self.payment_repository.ensure_webhook_event_for_processing(
                stripe_event_id=event_id,
                event_type=event_type,
                payload=event_payload
            )

            if stored_event.processed_at is not None:
                return {"received": True}
            
            if event_type == "checkout.session.completed":
                completed_order = await self._handle_checkout_session_completed(event_payload)
            elif event_type == "checkout.session.expired":
                await self._handle_checkout_session_expired(event_payload)
            else:
                logger.info("Ignoring Stripe event type %s", event_type)

            await self.payment_repository.mark_webhook_event_processed(stored_event)

        if completed_order is not None:
            try:
                await self.email_service.send_order_confirmation(completed_order)
            except Exception:
                logger.exception(
                    "Failed to send order confirmation email for %s",
                    completed_order.order_number,
                )

        return {"received": True}
    

    async def _handle_checkout_session_completed(self, event: dict) -> Order | None:
        session = event["data"]["object"]
        session_id = session["id"]

        order = await self.order_repository.get_order_by_stripe_checkout_session_id_for_update(
            session_id
        )

        if order is None:
            logger.warning("Stripe session completed for unknown session %s", session_id)
            return None

        if order.payment_status == "paid":
            return None

        if order.order_status in {"cancelled", "refunded"}:
            logger.warning(
                "Stripe session completed for non-payable order %s",
                order.order_number,
            )
            return None
        
        order.payment_status = "paid"
        order.order_status = "confirmed"
        order.stripe_payment_intent_id = string_or_none(session.get("payment_intent"))
        order.placed_at = datetime.now(UTC)

        await self.db.flush()

        return order

    
    async def _handle_checkout_session_expired(self, event: dict) -> None:
        session = event["data"]["object"]
        session_id = session["id"]

        order = await self.order_repository.get_order_by_stripe_checkout_session_id_for_update(
            session_id
        )

        if order is None:
            logger.warning("Stripe session expired for unknown session %s", session_id)
            return
        
        if order.payment_status == "paid" or order.order_status in {
            "confirmed",
            "processing",
            "shipped",
            "delivered",
            "cancelled",
            "refunded"
        }:
            return
        
        await self._restore_order_stock(order)

        order.payment_status = "failed"
        order.order_status = "cancelled"
        await self.db.flush()

    
    async def _restore_order_stock(self, order: Order) -> None:
        product_ids = [item.product_id for item in order.items]

        if any(product_id is None for product_id in product_ids):
            raise RuntimeError(f"Order {order.order_number} has deleted product snapshots.")
        
        products = await self.product_repository.get_products_by_ids_for_update(
            [product_id for product_id in product_ids if product_id is not None]
        )
        products_by_id = {product.id: product for product in products}

        for item in order.items:
            product = products_by_id.get(item.product_id)

            if product is None:
                raise RuntimeError(
                    f"Cannot restore stock for missing product {item.product_id}."
                )
            
            product.stock_quantity += item.quantity

            await self.inventory_service.record_order_cancelled(
                product=product,
                order_id=order.id,
                quantity=item.quantity    
            )
    
    def _validate_order_can_create_session(self, order: Order) -> None:
        if order.payment_status != "unpaid":
            raise PaymentError(
                409,
                "order_not_unpaid",
                "Stripe Checkout can only be created for unpaid orders.",
            )

        if order.order_status in {"cancelled", "refunded", "shipped", "delivered"}:
            raise PaymentError(
                409,
                "order_not_payable",
                "Order cannot be paid in its current status.",
            )

        if order.grand_total <= Decimal("0.00"):
            raise PaymentError(
                400,
                "zero_total_not_supported",
                "Stripe Checkout is not supported for zero-total orders.",
            )

    def _require_stripe_secret_key(self) -> None:
        if not settings.stripe_secret_key:
            raise PaymentError(
                500,
                "stripe_not_configured",
                "Stripe secret key is not configured.",
            )

    def _require_stripe_webhook_secret(self) -> None:
        if not settings.stripe_webhook_secret:
            raise PaymentError(
                500,
                "stripe_webhook_not_configured",
                "Stripe webhook secret is not configured.",
            )
