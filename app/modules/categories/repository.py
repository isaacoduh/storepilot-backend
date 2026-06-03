from uuid import UUID

from sqlalchemy import func, or_, select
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

    async def list_admin_categories(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
    ) -> tuple[list[Category], int]:
        filters = []

        if search:
            pattern = f"%{search}%"
            filters.append(or_(Category.name.ilike(pattern), Category.slug.ilike(pattern)))

        statement = select(Category)
        count_statement = select(func.count()).select_from(Category)

        if filters:
            statement = statement.where(*filters)
            count_statement = count_statement.where(*filters)

        statement = (
            statement.order_by(Category.sort_order.asc(), Category.name.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await self.db.execute(statement)
        count_result = await self.db.execute(count_statement)

        return list(result.scalars().all()), count_result.scalar_one()

    async def get_category_by_id(self, category_id: UUID) -> Category | None:
        result = await self.db.execute(
            select(Category).where(Category.id == category_id)
        )

        return result.scalar_one_or_none()

    async def get_category_by_slug(self, slug: str) -> Category | None:
        result = await self.db.execute(
            select(Category).where(Category.slug == slug)
        )

        return result.scalar_one_or_none()

    async def add_category(self, category: Category) -> Category:
        self.db.add(category)
        await self.db.flush()
        return category
