from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.dashboard.schemas import DashboardRecentOrder, DashboardTopProduct
from app.modules.orders.models import Order, OrderItem
from app.modules.products.models import Product

PAID_ORDER_STATUSES = ("confirmed", "processing", "shipped", "delivered")


class DashboardRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def total_revenue(self) -> Decimal:
        result = await self.db.execute(
            select(func.coalesce(func.sum(Order.grand_total), 0)).where(
                Order.payment_status == "paid",
                Order.order_status.in_(PAID_ORDER_STATUSES),
            )
        )
        return result.scalar_one()

    async def count_paid_orders(self) -> int:
        return await self._count_orders(
            Order.payment_status == "paid",
            Order.order_status.in_(PAID_ORDER_STATUSES),
        )

    async def count_pending_orders(self) -> int:
        return await self._count_orders(
            Order.payment_status.in_(("unpaid", "pending")),
            Order.order_status == "pending",
        )

    async def count_cancelled_orders(self) -> int:
        return await self._count_orders(
            Order.order_status.in_(("cancelled", "refunded")),
        )

    async def count_low_stock_products(self) -> int:
        result = await self.db.execute(
            select(func.count())
            .select_from(Product)
            .where(
                Product.is_active.is_(True),
                Product.stock_quantity <= Product.low_stock_threshold,
            )
        )
        return result.scalar_one()

    async def count_active_products(self) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(Product).where(Product.is_active.is_(True))
        )
        return result.scalar_one()

    async def recent_orders(self, limit: int = 8) -> list[DashboardRecentOrder]:
        result = await self.db.execute(
            select(Order).order_by(Order.created_at.desc()).limit(limit)
        )

        return [
            DashboardRecentOrder(
                order_id=order.id,
                order_number=order.order_number,
                customer_email=order.customer_email,
                customer_name=order.customer_name,
                status=order.order_status,
                payment_status=order.payment_status,
                grand_total=order.grand_total,
                currency=order.currency,
                created_at=order.created_at,
            )
            for order in result.scalars().all()
        ]

    async def top_products(self, limit: int = 5) -> list[DashboardTopProduct]:
        quantity_sold = func.sum(OrderItem.quantity)
        revenue = func.coalesce(func.sum(OrderItem.line_total), 0)

        result = await self.db.execute(
            select(
                OrderItem.product_id,
                OrderItem.product_name,
                OrderItem.product_sku,
                quantity_sold.label("quantity_sold"),
                revenue.label("revenue"),
            )
            .join(Order, Order.id == OrderItem.order_id)
            .where(
                Order.payment_status == "paid",
                Order.order_status.in_(PAID_ORDER_STATUSES),
            )
            .group_by(OrderItem.product_id, OrderItem.product_name, OrderItem.product_sku)
            .order_by(quantity_sold.desc())
            .limit(limit)
        )

        return [
            DashboardTopProduct(
                product_id=row.product_id,
                product_name=row.product_name,
                product_sku=row.product_sku,
                quantity_sold=int(row.quantity_sold),
                revenue=row.revenue,
            )
            for row in result
        ]

    async def _count_orders(self, *filters) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(Order).where(*filters)
        )
        return result.scalar_one()
