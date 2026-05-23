from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.products.models import Product


class ProductRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
    
    async def list_active_products(self) -> list[Product]:
        result = await self.db.execute(
            select(Product)
            .where(Product.is_active.is_(True))
            .order_by(Product.created_at.asc())
        )

        return list(result.scalars().all())
    

    async def get_active_product_by_slug(self, slug: str) -> Product | None:
        result = await self.db.execute(
            select(Product).where(
                Product.slug == slug,
                Product.is_active.is_(True)
            )
        )

        return result.scalar_one_or_none()