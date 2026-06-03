from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.categories.models import Category
from app.modules.categories.repository import CategoryRepository
from app.modules.categories.schemas import CategoryCreateRequest, CategoryUpdateRequest


@dataclass
class CategoryAdminError(Exception):
    status_code: int
    code: str
    message: str


class CategoryService:
    def __init__(
        self,
        repository: CategoryRepository,
        db: AsyncSession | None = None,
    ) -> None:
        self.repository = repository
        self.db = db

    async def list_active_categories(self) -> list[Category]:
        return await self.repository.list_active_categories()

    async def get_active_category_by_slug(self, slug: str) -> Category | None:
        return await self.repository.get_active_category_by_slug(slug)

    async def list_admin_categories(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
    ) -> tuple[list[Category], int]:
        return await self.repository.list_admin_categories(
            page=page,
            page_size=page_size,
            search=search,
        )

    async def get_admin_category(self, category_id: UUID) -> Category:
        category = await self.repository.get_category_by_id(category_id)

        if category is None:
            raise CategoryAdminError(404, "category_not_found", "Category not found.")

        return category

    async def create_category(self, request: CategoryCreateRequest) -> Category:
        await self._ensure_slug_available(request.slug)

        category = Category(**request.model_dump())
        return await self.repository.add_category(category)

    async def update_category(
        self,
        category_id: UUID,
        request: CategoryUpdateRequest,
    ) -> Category:
        category = await self.get_admin_category(category_id)
        data = request.model_dump(exclude_unset=True)

        if "slug" in data:
            await self._ensure_slug_available(data["slug"], category_id=category.id)

        for field, value in data.items():
            setattr(category, field, value)

        if self.db is not None:
            await self.db.flush()

        return category

    async def update_category_status(
        self,
        category_id: UUID,
        is_active: bool,
    ) -> Category:
        category = await self.get_admin_category(category_id)
        category.is_active = is_active

        if self.db is not None:
            await self.db.flush()

        return category

    async def _ensure_slug_available(
        self,
        slug: str,
        *,
        category_id: UUID | None = None,
    ) -> None:
        existing = await self.repository.get_category_by_slug(slug)

        if existing is not None and existing.id != category_id:
            raise CategoryAdminError(
                409,
                "category_slug_exists",
                "Category slug is already in use.",
            )
