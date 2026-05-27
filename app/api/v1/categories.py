from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.categories.repository import CategoryRepository
from app.modules.categories.schemas import CategoryResponse
from app.modules.categories.service import CategoryService

router = APIRouter(prefix="/categories", tags=["categories"])


def get_category_service(db: AsyncSession = Depends(get_db)) -> CategoryService:
    repository = CategoryRepository(db)
    return CategoryService(repository)


@router.get("", response_model=list[CategoryResponse])
async def list_categories(
    service: CategoryService = Depends(get_category_service),
) -> list[CategoryResponse]:
    return await service.list_active_categories()


@router.get("/{slug}", response_model=CategoryResponse)
async def get_category(
    slug: str,
    service: CategoryService = Depends(get_category_service),
) -> CategoryResponse:
    category = await service.get_active_category_by_slug(slug)

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )

    return category
