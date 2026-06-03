from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.modules.categories.repository import CategoryRepository
from app.modules.inventory.service import InventoryService
from app.modules.products.repository import ProductRepository
from app.modules.products.schemas import (
    AdminProductListResponse,
    ProductCreateRequest,
    ProductResponse,
    ProductStatusRequest,
    ProductUpdateRequest,
)
from app.modules.products.service import ProductAdminError, ProductService
from app.modules.users.models import User

router = APIRouter(
    prefix="/admin/products",
    tags=["admin-products"],
    dependencies=[Depends(require_admin)],
)


def get_product_service(db: AsyncSession = Depends(get_db)) -> ProductService:
    return ProductService(
        repository=ProductRepository(db),
        db=db,
        category_repository=CategoryRepository(db),
        inventory_service=InventoryService(db),
    )


@router.get("", response_model=AdminProductListResponse)
async def list_admin_products(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None, max_length=255),
    category: UUID | None = Query(default=None),
    status: str | None = Query(default=None, pattern="^(active|inactive)$"),
    service: ProductService = Depends(get_product_service),
    _: User = Depends(require_admin),
) -> AdminProductListResponse:
    products, total = await service.list_admin_products(
        page=page,
        page_size=page_size,
        search=search,
        category_id=category,
        status=status,
    )

    return AdminProductListResponse(
        items=[ProductResponse.model_validate(product) for product in products],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{product_id}", response_model=ProductResponse)
async def get_admin_product(
    product_id: UUID,
    service: ProductService = Depends(get_product_service),
    _: User = Depends(require_admin),
) -> ProductResponse:
    try:
        product = await service.get_admin_product(product_id)
        return ProductResponse.model_validate(product)
    except ProductAdminError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail={"code": error.code, "message": error.message},
        ) from error


@router.post("", response_model=ProductResponse, status_code=201)
async def create_admin_product(
    request: ProductCreateRequest,
    db: AsyncSession = Depends(get_db),
    service: ProductService = Depends(get_product_service),
    _: User = Depends(require_admin),
) -> ProductResponse:
    try:
        product = await service.create_product(request)
        await db.commit()
        return ProductResponse.model_validate(product)
    except ProductAdminError as error:
        await db.rollback()
        raise HTTPException(
            status_code=error.status_code,
            detail={"code": error.code, "message": error.message},
        ) from error


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_admin_product(
    product_id: UUID,
    request: ProductUpdateRequest,
    db: AsyncSession = Depends(get_db),
    service: ProductService = Depends(get_product_service),
    _: User = Depends(require_admin),
) -> ProductResponse:
    try:
        product = await service.update_product(product_id, request)
        await db.commit()
        return ProductResponse.model_validate(product)
    except ProductAdminError as error:
        await db.rollback()
        raise HTTPException(
            status_code=error.status_code,
            detail={"code": error.code, "message": error.message},
        ) from error


@router.patch("/{product_id}/status", response_model=ProductResponse)
async def update_admin_product_status(
    product_id: UUID,
    request: ProductStatusRequest,
    db: AsyncSession = Depends(get_db),
    service: ProductService = Depends(get_product_service),
    _: User = Depends(require_admin),
) -> ProductResponse:
    try:
        product = await service.update_product_status(product_id, request.is_active)
        await db.commit()
        return ProductResponse.model_validate(product)
    except ProductAdminError as error:
        await db.rollback()
        raise HTTPException(
            status_code=error.status_code,
            detail={"code": error.code, "message": error.message},
        ) from error
