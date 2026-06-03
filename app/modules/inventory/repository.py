from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.models import InventoryMovement
from app.modules.inventory.schemas import InventoryMovementResponse
from app.modules.products.models import Product


class InventoryRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_movements(
        self,
        *,
        page: int,
        page_size: int,
        product_id: UUID | None = None,
        movement_type: str | None = None,
    ) -> tuple[list[InventoryMovementResponse], int]:
        filters = []

        if product_id is not None:
            filters.append(InventoryMovement.product_id == product_id)

        if movement_type:
            filters.append(InventoryMovement.movement_type == movement_type)

        statement = (
            select(InventoryMovement, Product.name, Product.sku)
            .join(Product, Product.id == InventoryMovement.product_id)
            .order_by(InventoryMovement.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        count_statement = select(func.count()).select_from(InventoryMovement)

        if filters:
            statement = statement.where(*filters)
            count_statement = count_statement.where(*filters)

        result = await self.db.execute(statement)
        count_result = await self.db.execute(count_statement)

        items = [
            InventoryMovementResponse(
                id=movement.id,
                product_id=movement.product_id,
                product_name=product_name,
                product_sku=product_sku,
                order_id=movement.order_id,
                movement_type=movement.movement_type,
                quantity_delta=movement.quantity_delta,
                stock_after=movement.stock_after,
                reason=movement.reason,
                created_at=movement.created_at,
            )
            for movement, product_name, product_sku in result.all()
        ]

        return items, count_result.scalar_one()

    async def list_low_stock_products(
        self,
        *,
        page: int,
        page_size: int,
    ) -> tuple[list[Product], int]:
        filters = [
            Product.is_active.is_(True),
            Product.stock_quantity <= Product.low_stock_threshold,
        ]

        statement = (
            select(Product)
            .where(*filters)
            .order_by(Product.stock_quantity.asc(), Product.name.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        count_statement = select(func.count()).select_from(Product).where(*filters)

        result = await self.db.execute(statement)
        count_result = await self.db.execute(count_statement)

        return list(result.scalars().all()), count_result.scalar_one()
