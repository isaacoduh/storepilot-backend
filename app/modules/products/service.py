from app.modules.products.models import Product
from app.modules.products.repository import ProductRepository


class ProductService:
    def __init__(self, repository: ProductRepository) -> None:
        self.repository = repository

    async def list_active_products(
        self,
        category_slug: str | None = None,
    ) -> list[Product]:
        return await self.repository.list_active_products(category_slug=category_slug)

    async def get_active_product_by_slug(self, slug: str) -> Product | None:
        return await self.repository.get_active_product_by_slug(slug)
