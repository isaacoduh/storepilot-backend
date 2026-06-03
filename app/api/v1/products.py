from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.products.repository import ProductRepository
from app.modules.products.schemas import (
    ProductLookupRequest,
    ProductLookupResponse,
    ProductResponse,
)
from app.modules.products.service import ProductService

router = APIRouter(prefix="/products", tags=["products"])


def get_product_service(db: AsyncSession = Depends(get_db)) -> ProductService:
    repository = ProductRepository(db)
    return ProductService(repository)


@router.get("", response_model=list[ProductResponse])
async def list_products(
    category: str | None = Query(default=None),
    service: ProductService = Depends(get_product_service),
) -> list[ProductResponse]:
    return await service.list_active_products(category_slug=category)


@router.get("/{slug}", response_model=ProductResponse)
async def get_product(
    slug: str,
    service: ProductService = Depends(get_product_service),
) -> ProductResponse:
    product = await service.get_active_product_by_slug(slug)

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    return product

@router.post("/lookup", response_model=list[ProductLookupResponse])
async def lookup_products(
    request: ProductLookupRequest,
    service: ProductService = Depends(get_product_service),
) -> list[ProductLookupResponse]:
    return await service.lookup_active_products_by_ids(request.product_ids)

