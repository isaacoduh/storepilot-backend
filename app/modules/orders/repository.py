from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload
from app.modules.orders.models import Order, OrderItem

class OrderRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
    
    async def add_order(self, order: Order) -> Order:
        self.db.add(order)
        await self.db.flush()
        return order
    
    async def add_order_items(self, items: list[OrderItem]) -> list[OrderItem]:
        self.db.add_all(items)
        await self.db.flush()
        return items
    
    async def get_order_by_id_for_update(self, order_id: UUID) -> Order | None:
        result = await self.db.execute(
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.id == order_id)
            .with_for_update()
        )

        return result.scalar_one_or_none()
    
    async def get_order_by_stripe_checkout_session_id_for_update(
        self,
        stripe_checkout_session_id: str,
    ) -> Order | None:
        result = await self.db.execute(
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.stripe_checkout_session_id == stripe_checkout_session_id)
            .with_for_update()
        )
        
        return result.scalar_one_or_none()
    
    async def get_order_by_number_and_email(
        self,
        *,
        order_number: str,
        email: str,
    ) -> Order | None:
        result = await self.db.execute(
            select(Order)
            .options(selectinload(Order.items))
            .where(
                Order.order_number == order_number,
                Order.customer_email == email,
            )
        )

        return result.scalar_one_or_none()

    async def list_admin_orders(
        self,
        *,
        page: int,
        page_size: int,
        status: str | None = None,
        payment_status: str | None = None,
        search: str | None = None,
    ) -> tuple[list[Order], int]:
        filters = []

        if status:
            filters.append(Order.order_status == status)

        if payment_status:
            filters.append(Order.payment_status == payment_status)

        if search:
            pattern = f"%{search}%"
            filters.append(
                or_(
                    Order.order_number.ilike(pattern),
                    Order.customer_email.ilike(pattern),
                    Order.customer_name.ilike(pattern),
                )
            )

        statement = select(Order).options(selectinload(Order.items))
        count_statement = select(func.count()).select_from(Order)

        if filters:
            statement = statement.where(*filters)
            count_statement = count_statement.where(*filters)

        statement = (
            statement.order_by(Order.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await self.db.execute(statement)
        count_result = await self.db.execute(count_statement)

        return list(result.scalars().all()), count_result.scalar_one()

    async def get_order_by_id(self, order_id: UUID) -> Order | None:
        result = await self.db.execute(
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.id == order_id)
        )

        return result.scalar_one_or_none()
        
