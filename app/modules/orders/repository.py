from sqlalchemy.ext.asyncio import AsyncSession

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
        