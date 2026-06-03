from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.categories.repository import CategoryRepository
from app.modules.inventory.service import InventoryService
from app.modules.products.models import Product
from app.modules.products.repository import ProductRepository
from app.modules.products.schemas import ProductCreateRequest, ProductUpdateRequest


@dataclass
class ProductAdminError(Exception):
    status_code: int
    code: str
    message: str


class ProductService:
    def __init__(
        self,
        repository: ProductRepository,
        db: AsyncSession | None = None,
        category_repository: CategoryRepository | None = None,
        inventory_service: InventoryService | None = None,
    ) -> None:
        self.repository = repository
        self.db = db
        self.category_repository = category_repository
        self.inventory_service = inventory_service

    async def list_active_products(
        self,
        category_slug: str | None = None,
    ) -> list[Product]:
        return await self.repository.list_active_products(category_slug=category_slug)

    async def get_active_product_by_slug(self, slug: str) -> Product | None:
        return await self.repository.get_active_product_by_slug(slug)

    async def lookup_active_products_by_ids(
        self,
        product_ids: list[UUID],
    ) -> list[Product]:
        return await self.repository.get_active_products_by_ids(product_ids)

    async def list_admin_products(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        category_id: UUID | None = None,
        status: str | None = None,
    ) -> tuple[list[Product], int]:
        return await self.repository.list_admin_products(
            page=page,
            page_size=page_size,
            search=search,
            category_id=category_id,
            status=status,
        )

    async def get_admin_product(self, product_id: UUID) -> Product:
        product = await self.repository.get_product_by_id(product_id)

        if product is None:
            raise ProductAdminError(404, "product_not_found", "Product not found.")

        return product

    async def create_product(self, request: ProductCreateRequest) -> Product:
        await self._validate_category_exists(request.category_id)
        await self._ensure_slug_available(request.slug)
        await self._ensure_sku_available(request.sku)

        product = Product(**request.model_dump())
        return await self.repository.add_product(product)

    async def update_product(
        self,
        product_id: UUID,
        request: ProductUpdateRequest,
    ) -> Product:
        product = await self.repository.get_product_by_id_for_update(product_id)

        if product is None:
            raise ProductAdminError(404, "product_not_found", "Product not found.")

        data = request.model_dump(exclude_unset=True)

        if "category_id" in data:
            await self._validate_category_exists(data["category_id"])

        if "slug" in data:
            await self._ensure_slug_available(data["slug"], product_id=product.id)

        if "sku" in data:
            await self._ensure_sku_available(data["sku"], product_id=product.id)

        old_stock = product.stock_quantity

        for field, value in data.items():
            setattr(product, field, value)

        if "stock_quantity" in data and product.stock_quantity != old_stock:
            if self.inventory_service is None:
                raise RuntimeError("Inventory service is required for stock edits.")

            await self.inventory_service.record_manual_adjustment(
                product=product,
                quantity_delta=product.stock_quantity - old_stock,
                reason="Admin product stock adjustment",
            )

        if self.db is not None:
            await self.db.flush()

        return product

    async def update_product_status(
        self,
        product_id: UUID,
        is_active: bool,
    ) -> Product:
        product = await self.get_admin_product(product_id)
        product.is_active = is_active

        if self.db is not None:
            await self.db.flush()

        return product

    async def _validate_category_exists(self, category_id: UUID) -> None:
        if self.category_repository is None:
            raise RuntimeError("Category repository is required for admin products.")

        category = await self.category_repository.get_category_by_id(category_id)

        if category is None:
            raise ProductAdminError(400, "category_not_found", "Category not found.")

    async def _ensure_slug_available(
        self,
        slug: str,
        *,
        product_id: UUID | None = None,
    ) -> None:
        existing = await self.repository.get_product_by_slug(slug)

        if existing is not None and existing.id != product_id:
            raise ProductAdminError(
                409,
                "product_slug_exists",
                "Product slug is already in use.",
            )

    async def _ensure_sku_available(
        self,
        sku: str,
        *,
        product_id: UUID | None = None,
    ) -> None:
        existing = await self.repository.get_product_by_sku(sku)

        if existing is not None and existing.id != product_id:
            raise ProductAdminError(
                409,
                "product_sku_exists",
                "Product SKU is already in use.",
            )
