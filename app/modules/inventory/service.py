from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.models import InventoryMovement
from app.modules.products.models import Product

class InventoryService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
    
    async def record_order_purchase(
        self,
        *,
        product: Product,
        order_id: UUID,
        quantity: int
    ) -> InventoryMovement:
        movement = InventoryMovement(
            product_id=product.id,
            order_id=order_id,
            movement_type="order_purchase",
            quantity_delta=-quantity,
            stock_after=product.stock_quantity,
            reason="Checkout order purchase",
        )

        self.db.add(movement)
        await self.db.flush()

        return movement
    

    async def record_order_cancelled(
        self,
        *,
        product: Product,
        order_id: UUID,
        quantity: int
    ) -> InventoryMovement:
        movement = InventoryMovement(
            product_id=product.id,
            order_id=order_id,
            movement_type="order_cancelled",
            quantity_delta=quantity,
            stock_after=product.stock_quantity,
            reason="Stripe checkout session expired"
        )

        self.db.add(movement)
        await self.db.flush()

        return movement

    async def record_manual_adjustment(
        self,
        *,
        product: Product,
        quantity_delta: int,
        reason: str,
    ) -> InventoryMovement:
        movement = InventoryMovement(
            product_id=product.id,
            order_id=None,
            movement_type="manual_adjustment",
            quantity_delta=quantity_delta,
            stock_after=product.stock_quantity,
            reason=reason,
        )

        self.db.add(movement)
        await self.db.flush()

        return movement
