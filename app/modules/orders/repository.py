from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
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
        