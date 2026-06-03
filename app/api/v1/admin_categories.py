from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.modules.categories.repository import CategoryRepository
from app.modules.categories.schemas import (
    AdminCategoryListResponse,
    CategoryCreateRequest,
    CategoryResponse,
    CategoryStatusRequest,
    CategoryUpdateRequest,
)
from app.modules.categories.service import CategoryAdminError, CategoryService
from app.modules.users.models import User

router = APIRouter(
    prefix="/admin/categories",
    tags=["admin-categories"],
    dependencies=[Depends(require_admin)],
)


def get_category_service(db: AsyncSession = Depends(get_db)) -> CategoryService:
    return CategoryService(CategoryRepository(db), db=db)


@router.get("", response_model=AdminCategoryListResponse)
async def list_admin_categories(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    search: str | None = Query(default=None, max_length=255),
    service: CategoryService = Depends(get_category_service),
    _: User = Depends(require_admin),
) -> AdminCategoryListResponse:
    categories, total = await service.list_admin_categories(
        page=page,
        page_size=page_size,
        search=search,
    )

    return AdminCategoryListResponse(
        items=[CategoryResponse.model_validate(category) for category in categories],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{category_id}", response_model=CategoryResponse)
async def get_admin_category(
    category_id: UUID,
    service: CategoryService = Depends(get_category_service),
    _: User = Depends(require_admin),
) -> CategoryResponse:
    try:
        category = await service.get_admin_category(category_id)
        return CategoryResponse.model_validate(category)
    except CategoryAdminError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail={"code": error.code, "message": error.message},
        ) from error


@router.post("", response_model=CategoryResponse, status_code=201)
async def create_admin_category(
    request: CategoryCreateRequest,
    db: AsyncSession = Depends(get_db),
    service: CategoryService = Depends(get_category_service),
    _: User = Depends(require_admin),
) -> CategoryResponse:
    try:
        category = await service.create_category(request)
        await db.commit()
        return CategoryResponse.model_validate(category)
    except CategoryAdminError as error:
        await db.rollback()
        raise HTTPException(
            status_code=error.status_code,
            detail={"code": error.code, "message": error.message},
        ) from error


@router.patch("/{category_id}", response_model=CategoryResponse)
async def update_admin_category(
    category_id: UUID,
    request: CategoryUpdateRequest,
    db: AsyncSession = Depends(get_db),
    service: CategoryService = Depends(get_category_service),
    _: User = Depends(require_admin),
) -> CategoryResponse:
    try:
        category = await service.update_category(category_id, request)
        await db.commit()
        return CategoryResponse.model_validate(category)
    except CategoryAdminError as error:
        await db.rollback()
        raise HTTPException(
            status_code=error.status_code,
            detail={"code": error.code, "message": error.message},
        ) from error


@router.patch("/{category_id}/status", response_model=CategoryResponse)
async def update_admin_category_status(
    category_id: UUID,
    request: CategoryStatusRequest,
    db: AsyncSession = Depends(get_db),
    service: CategoryService = Depends(get_category_service),
    _: User = Depends(require_admin),
) -> CategoryResponse:
    try:
        category = await service.update_category_status(category_id, request.is_active)
        await db.commit()
        return CategoryResponse.model_validate(category)
    except CategoryAdminError as error:
        await db.rollback()
        raise HTTPException(
            status_code=error.status_code,
            detail={"code": error.code, "message": error.message},
        ) from error
