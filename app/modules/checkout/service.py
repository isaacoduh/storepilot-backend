from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.checkout.schemas import (
    CheckoutItemResponse,
    CheckoutRequest,
    CheckoutResponse,
)
from app.modules.coupons.models import Coupon
from app.modules.coupons.repository import CouponRepository
from app.modules.inventory.service import InventoryService
from app.modules.orders.models import Order, OrderItem
from app.modules.orders.repository import OrderRepository
from app.modules.products.models import Product
from app.modules.products.repository import ProductRepository
from app.modules.store_settings.repository import StoreSettingsRepository
from app.modules.checkout.schemas import CheckoutPreviewResponse


MONEY = Decimal("0.01")

@dataclass
class CheckoutError(Exception):
    status_code: int
    code: str
    message: str
    product_id: UUID | None = None


@dataclass(frozen=True)
class CheckoutCalculation:
    currency: str
    subtotal: Decimal
    discount_total: Decimal
    shipping_total: Decimal
    tax_total: Decimal
    grand_total: Decimal
    items: list[CheckoutItemResponse]
    products_by_id: dict[UUID, Product]
    quantities: dict[UUID, int]
    coupon: Coupon | None


class CheckoutService:
    def __init__(
        self,
        *,
        db: AsyncSession,
        product_repository: ProductRepository,
        coupon_repository: CouponRepository,
        order_repository: OrderRepository,
        store_settings_repository: StoreSettingsRepository,
        inventory_service: InventoryService
    ) -> None:
        self.db = db
        self.product_repository = product_repository
        self.coupon_repository = coupon_repository
        self.order_repository = order_repository
        self.store_settings_repository = store_settings_repository
        self.inventory_service = inventory_service

    
    async def checkout(self, request: CheckoutRequest) -> CheckoutResponse:
        quantities = self._normalize_items(request)

        async with self.db.begin():
            calculation = await self._calculate_checkout(request, lock_rows=True)

            order = Order(
                order_number=self._generate_order_number(),
                user_id=None,
                customer_email=str(request.customer_email),
                customer_name=request.shipping_address.full_name,
                shipping_address=request.shipping_address.model_dump(),
                subtotal=calculation.subtotal,
                discount_total=calculation.discount_total,
                shipping_total=calculation.shipping_total,
                tax_total=calculation.tax_total,
                grand_total=calculation.grand_total,
                currency=calculation.currency,
                coupon_code=calculation.coupon.code if calculation.coupon is not None else None,
                payment_status="unpaid",
                order_status="pending",
                placed_at=None,
            )

            await self.order_repository.add_order(order)

            order_items: list[OrderItem] = []

            for item in calculation.items:
                product = calculation.products_by_id[item.product_id]
                product.stock_quantity -= item.quantity

                order_items.append(
                    OrderItem(
                        order_id=order.id,
                        product_id=product.id,
                        product_name=item.product_name,
                        product_sku=item.product_sku,
                        product_unit=product.unit,
                        quantity=item.quantity,
                        unit_price=item.unit_price,
                        line_total=item.line_total,
                    )
                )

            await self.order_repository.add_order_items(order_items)

            for product_id, quantity in calculation.quantities.items():
                await self.inventory_service.record_order_purchase(
                    product=calculation.products_by_id[product_id],
                    order_id=order.id,
                    quantity=quantity,
                )

            if calculation.coupon is not None:
                calculation.coupon.used_count += 1

        return CheckoutResponse(
            order_id=order.id,
            order_number=order.order_number,
            status=order.order_status,
            payment_status=order.payment_status,
            currency=order.currency,
            subtotal=order.subtotal,
            discount_total=order.discount_total,
            shipping_total=order.shipping_total,
            tax_total=order.tax_total,
            grand_total=order.grand_total,
            items=calculation.items,
        )
    
    async def preview(self, request: CheckoutResponse) -> CheckoutPreviewResponse:
        calculation = await self._calculate_checkout(request, lock_rows=False)
        return CheckoutPreviewResponse(
            currency=calculation.currency,
            subtotal=calculation.subtotal,
            discount_total=calculation.discount_total,
            shipping_total=calculation.shipping_total,
            tax_total=calculation.tax_total,
            grand_total=calculation.grand_total,
            items=calculation.items,
        )


    async def _calculate_checkout(
        self,
        request: CheckoutRequest,
        *,
        lock_rows: bool,
    ) -> CheckoutCalculation:
        quantities = self._normalize_items(request)

        if lock_rows:
            products = await self.product_repository.get_products_by_ids_for_update(
                list(quantities.keys())
            )
        else:
            products = await self.product_repository.get_products_by_ids(
                list(quantities.keys())
            )

        products_by_id = {product.id: product for product in products}
        self._validate_products(quantities, products_by_id)

        currency = self._resolve_currency(products)
        subtotal = self._calculate_subtotal(quantities, products_by_id)

        coupon = await self._get_valid_coupon(
            request.coupon_code,
            lock_row=lock_rows,
        )
        discount_total = self._calculate_discount(coupon, subtotal)

        settings = await self.store_settings_repository.get_store_settings()
        if settings is None:
            raise CheckoutError(
                status_code=404,
                code="store_settings_not_found",
                message="Store settings not found.",
            )

        shipping_total = self._calculate_shipping(
            subtotal=subtotal,
            discount_total=discount_total,
            flat_shipping_fee=settings.flat_shipping_fee,
            free_shipping_threshold=settings.free_shipping_threshold,
        )

        tax_total = Decimal("0.00")
        grand_total = self._money(subtotal - discount_total + shipping_total + tax_total)

        response_items = [
            CheckoutItemResponse(
                product_id=product.id,
                product_name=product.name,
                product_sku=product.sku,
                quantity=quantities[product.id],
                unit_price=product.price,
                line_total=self._money(product.price * quantities[product.id]),
            )
            for product in products
        ]

        return CheckoutCalculation(
            currency=currency,
            subtotal=subtotal,
            discount_total=discount_total,
            shipping_total=shipping_total,
            tax_total=tax_total,
            grand_total=grand_total,
            items=response_items,
            products_by_id=products_by_id,
            quantities=quantities,
            coupon=coupon,
        )


    def _normalize_items(self, request: CheckoutRequest) -> dict[UUID, int]:
        quantities: dict[UUID, int] = {}

        for item in request.items:
            quantities[item.product_id] = quantities.get(item.product_id, 0) + item.quantity
        
        return quantities
    
    def _validate_products(
        self,
        quantities: dict[UUID, int],
        products_by_id: dict[UUID, Product]
    ) -> None:
        for product_id, quantity in quantities.items():
            product = products_by_id.get(product_id)

            if product is None:
                raise CheckoutError(
                    status_code=404,
                    code="product_not_found",
                    message="Product not found.",
                    product_id=product_id,
                )

            if not product.is_active:
                raise CheckoutError(
                    status_code=400,
                    code="product_inactive",
                    message="Product is inactive.",
                    product_id=product_id,
                )

            if quantity <= 0:
                raise CheckoutError(
                    status_code=400,
                    code="invalid_quantity",
                    message="Quantity must be greater than zero.",
                    product_id=product_id,
                )

            if product.stock_quantity < quantity:
                raise CheckoutError(
                    status_code=409,
                    code="insufficient_stock",
                    message="Insufficient stock for product.",
                    product_id=product_id,
                )
    
    
    def _resolve_currency(self, products: list[Product]) -> str:
        currencies = {product.currency for product in products}

        if len(currencies) != 1:
            raise CheckoutError(
                status_code=400,
                code="mixed_currency_cart",
                message="Cart contains products with mixed currencies."
            )
        
        return currencies.pop()
    
    def _calculate_subtotal(
        self,
        quantities: dict[UUID, int],
        products_by_id: dict[UUID, Product],
    ) -> Decimal:
        subtotal = Decimal("0.00")

        for product_id, quantity in quantities.items():
            product = products_by_id[product_id]
            subtotal += product.price * quantity
        
        return self._money(subtotal)
    
    async def _get_valid_coupon(
        self,
        coupon_code: str | None,
        *,
        lock_row: bool,
    ) -> Coupon | None:
        if coupon_code is None:
            return None

        if lock_row:
            coupon = await self.coupon_repository.get_coupon_by_code_for_update(coupon_code)
        else:
            coupon = await self.coupon_repository.get_coupon_by_code(coupon_code)

        if coupon is None:
            raise CheckoutError(
                status_code=404,
                code="coupon_not_found",
                message="Coupon not found.",
            )

        if not coupon.is_active:
            raise CheckoutError(
                status_code=400,
                code="coupon_inactive",
                message="Coupon is inactive.",
            )
        
        now = datetime.now(UTC)
        if coupon.expires_at is not None and coupon.expires_at <= now:
            raise CheckoutError(
                status_code=400,
                code="coupon_expired",
                message="Coupon has expired.",
            )
        
        if coupon.usage_limit is not None and coupon.used_count >= coupon.usage_limit:
            raise CheckoutError(
                status_code=409,
                code="coupon_usage_limit_exceeded",
                message="Coupon usage limit has been exceeded.",
            )
        
        return coupon
    
    def _calculate_discount(self, coupon: Coupon | None, subtotal: Decimal) -> Decimal:
        if coupon is None:
            return Decimal("0.00")
        
        if coupon.discount_type == "percentage":
            discount = subtotal * (coupon.discount_value / Decimal("100"))
        elif coupon.discount_type == "fixed_amount":
            discount = coupon.discount_value
        else:
            raise CheckoutError(
                status_code=400,
                code="unsupported_coupon_type",
                message="Unsupported coupon discount type."
            )
        
        return min(self._money(discount), subtotal)
    
    def _calculate_shipping(
        self,
        *,
        subtotal: Decimal,
        discount_total: Decimal,
        flat_shipping_fee: Decimal,
        free_shipping_threshold: Decimal | None,        
    ) -> Decimal:
        discounted_subtotal = self._money(subtotal - discount_total)
        
        if(free_shipping_threshold is not None and discounted_subtotal >= free_shipping_threshold):
            return Decimal("0.00")
        
        return self._money(flat_shipping_fee)
    
    def _generate_order_number(self) -> str:
        today = datetime.now(UTC).strftime("%Y%m%d")
        suffix = uuid4().hex[:8].upper()
        return f"SP-{today}-{suffix}"
    
    def _money(self, value: Decimal) -> Decimal:
        return value.quantize(MONEY, rounding=ROUND_HALF_UP)

    
