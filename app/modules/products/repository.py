from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


from app.modules.categories.models import Category
from app.modules.products.models import Product


class ProductRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_active_products(
        self,
        category_slug: str | None = None,
    ) -> list[Product]:
        statement = (
            select(Product)
            .where(Product.is_active.is_(True))
            .order_by(Product.created_at.asc())
        )

        if category_slug is not None:
            statement = (
                statement
                .join(Category, Product.category_id == Category.id)
                .where(
                    Category.slug == category_slug,
                    Category.is_active.is_(True),
                )
            )

        result = await self.db.execute(statement)

        return list(result.scalars().all())

    async def get_active_product_by_slug(self, slug: str) -> Product | None:
        result = await self.db.execute(
            select(Product).where(
                Product.slug == slug,
                Product.is_active.is_(True),
            )
        )

        return result.scalar_one_or_none()
    
    
    async def get_products_by_ids_for_update(
        self,
        product_ids: list[UUID]
    ) -> list[Product]:
        if not product_ids:
            return []
        
        result = await self.db.execute(
            select(Product)
            .where(Product.id.in_(product_ids))
            .order_by(Product.id.asc())
            .with_for_update()
        )

        return list(result.scalars().all())
    
    async def get_active_products_by_ids(
        self,
        product_ids: list[UUID],
    ) -> list[Product]:
        if not product_ids:
            return []

        result = await self.db.execute(
            select(Product)
            .where(
                Product.id.in_(product_ids),
                Product.is_active.is_(True),
            )
            .order_by(Product.id.asc())
        )

        return list(result.scalars().all())

    async def get_products_by_ids(
        self,
        product_ids: list[UUID],
    ) -> list[Product]:
        if not product_ids:
            return []

        result = await self.db.execute(
            select(Product)
            .where(Product.id.in_(product_ids))
            .order_by(Product.id.asc())
        )

        return list(result.scalars().all())

