from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.service import InventoryService
from app.modules.orders.models import Order
from app.modules.orders.repository import OrderRepository
from app.modules.orders.schemas import AdminOrderItemResponse, AdminOrderResponse
from app.modules.products.repository import ProductRepository


@dataclass
class OrderAdminError(Exception):
    status_code: int
    code: str
    message: str


class OrderService:
    allowed_transitions = {
        "pending": {"cancelled"},
        "confirmed": {"processing"},
        "processing": {"shipped"},
        "shipped": {"delivered"},
        "delivered": set(),
        "cancelled": set(),
        "refunded": set(),
    }

    def __init__(
        self,
        *,
        db: AsyncSession,
        order_repository: OrderRepository,
        product_repository: ProductRepository,
        inventory_service: InventoryService,
    ) -> None:
        self.db = db
        self.order_repository = order_repository
        self.product_repository = product_repository
        self.inventory_service = inventory_service

    async def list_admin_orders(
        self,
        *,
        page: int,
        page_size: int,
        status: str | None = None,
        payment_status: str | None = None,
        search: str | None = None,
    ) -> tuple[list[Order], int]:
        return await self.order_repository.list_admin_orders(
            page=page,
            page_size=page_size,
            status=status,
            payment_status=payment_status,
            search=search,
        )

    async def get_admin_order(self, order_id: UUID) -> Order:
        order = await self.order_repository.get_order_by_id(order_id)

        if order is None:
            raise OrderAdminError(404, "order_not_found", "Order not found.")

        return order

    async def update_order_status(self, order_id: UUID, new_status: str) -> Order:
        order = await self.order_repository.get_order_by_id_for_update(order_id)

        if order is None:
            raise OrderAdminError(404, "order_not_found", "Order not found.")

        current_status = order.order_status

        if new_status == current_status:
            return order

        allowed = self.allowed_transitions.get(current_status, set())

        if new_status not in allowed:
            raise OrderAdminError(
                409,
                "invalid_order_status_transition",
                f"Cannot move order from {current_status} to {new_status}.",
            )

        if new_status == "cancelled":
            if current_status != "pending" or order.payment_status == "paid":
                raise OrderAdminError(
                    409,
                    "order_cannot_be_cancelled",
                    "Only unpaid pending orders can be cancelled by admin.",
                )

            await self._restore_order_stock(order)
            order.payment_status = "failed"

        order.order_status = new_status
        await self.db.flush()

        return order

    async def _restore_order_stock(self, order: Order) -> None:
        product_ids = [item.product_id for item in order.items]

        if any(product_id is None for product_id in product_ids):
            raise OrderAdminError(
                409,
                "order_contains_deleted_product",
                "Cannot restore stock for an order with deleted product snapshots.",
            )

        products = await self.product_repository.get_products_by_ids_for_update(
            [product_id for product_id in product_ids if product_id is not None]
        )
        products_by_id = {product.id: product for product in products}

        for item in order.items:
            product = products_by_id.get(item.product_id)

            if product is None:
                raise OrderAdminError(
                    409,
                    "order_product_missing",
                    "Cannot restore stock for a missing product.",
                )

            product.stock_quantity += item.quantity

            await self.inventory_service.record_order_cancelled(
                product=product,
                order_id=order.id,
                quantity=item.quantity,
            )


def build_admin_order_response(order: Order) -> AdminOrderResponse:
    return AdminOrderResponse(
        order_id=order.id,
        order_number=order.order_number,
        status=order.order_status,
        payment_status=order.payment_status,
        customer_email=order.customer_email,
        customer_name=order.customer_name,
        shipping_address=order.shipping_address,
        currency=order.currency,
        subtotal=order.subtotal,
        discount_total=order.discount_total,
        shipping_total=order.shipping_total,
        tax_total=order.tax_total,
        grand_total=order.grand_total,
        coupon_code=order.coupon_code,
        stripe_checkout_session_id=order.stripe_checkout_session_id,
        stripe_payment_intent_id=order.stripe_payment_intent_id,
        notes=order.notes,
        placed_at=order.placed_at,
        created_at=order.created_at,
        updated_at=order.updated_at,
        items=[
            AdminOrderItemResponse(
                product_id=item.product_id,
                product_name=item.product_name,
                product_sku=item.product_sku,
                product_unit=item.product_unit,
                quantity=item.quantity,
                unit_price=item.unit_price,
                line_total=item.line_total,
            )
            for item in order.items
        ],
    )
