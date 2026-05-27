from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.categories.models import Category

class CategoryRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
    
    async def list_active_categories(self) -> list[Category]:
        result = await self.db.execute(
            select(Category).where(Category.is_active.is_(True))
            .order_by(Category.sort_order.asc(), Category.name.asc())    
        )

        return list(result.scalars().all())
    
    async def get_active_category_by_slug(self, slug: str) -> Category | None:
        result = await self.db.execute(
            select(Category).where(
                Category.slug == slug,
                Category.is_active.is_(True),
            )
        )

        return result.scalar_one_or_none()