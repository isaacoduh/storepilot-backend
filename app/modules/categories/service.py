from app.modules.categories.models import Category
from app.modules.categories.repository import CategoryRepository


class CategoryService:
    def __init__(self, repository: CategoryRepository) -> None:
        self.repository = repository

    async def list_active_categories(self) -> list[Category]:
        return await self.repository.list_active_categories()

    async def get_active_category_by_slug(self, slug: str) -> Category | None:
        return await self.repository.get_active_category_by_slug(slug)
