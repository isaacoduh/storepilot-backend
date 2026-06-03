from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession


from app.modules.categories.models import Category
from app.modules.products.models import Product


class ProductRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_active_products(
        self,
        category_slug: str | None = None,
    ) -> list[Product]:
        statement = (
            select(Product)
            .where(Product.is_active.is_(True))
            .order_by(Product.created_at.asc())
        )

        if category_slug is not None:
            statement = (
                statement
                .join(Category, Product.category_id == Category.id)
                .where(
                    Category.slug == category_slug,
                    Category.is_active.is_(True),
                )
            )

        result = await self.db.execute(statement)

        return list(result.scalars().all())

    async def get_active_product_by_slug(self, slug: str) -> Product | None:
        result = await self.db.execute(
            select(Product).where(
                Product.slug == slug,
                Product.is_active.is_(True),
            )
        )

        return result.scalar_one_or_none()
    
    
    async def get_products_by_ids_for_update(
        self,
        product_ids: list[UUID]
    ) -> list[Product]:
        if not product_ids:
            return []
        
        result = await self.db.execute(
            select(Product)
            .where(Product.id.in_(product_ids))
            .order_by(Product.id.asc())
            .with_for_update()
        )

        return list(result.scalars().all())
    
    async def get_active_products_by_ids(
        self,
        product_ids: list[UUID],
    ) -> list[Product]:
        if not product_ids:
            return []

        result = await self.db.execute(
            select(Product)
            .where(
                Product.id.in_(product_ids),
                Product.is_active.is_(True),
            )
            .order_by(Product.id.asc())
        )

        return list(result.scalars().all())

    async def get_products_by_ids(
        self,
        product_ids: list[UUID],
    ) -> list[Product]:
        if not product_ids:
            return []

        result = await self.db.execute(
            select(Product)
            .where(Product.id.in_(product_ids))
            .order_by(Product.id.asc())
        )

        return list(result.scalars().all())

    async def list_admin_products(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        category_id: UUID | None = None,
        status: str | None = None,
    ) -> tuple[list[Product], int]:
        filters = []

        if search:
            pattern = f"%{search}%"
            filters.append(
                or_(
                    Product.name.ilike(pattern),
                    Product.slug.ilike(pattern),
                    Product.sku.ilike(pattern),
                )
            )

        if category_id is not None:
            filters.append(Product.category_id == category_id)

        if status == "active":
            filters.append(Product.is_active.is_(True))
        elif status == "inactive":
            filters.append(Product.is_active.is_(False))

        statement = select(Product)
        count_statement = select(func.count()).select_from(Product)

        if filters:
            statement = statement.where(*filters)
            count_statement = count_statement.where(*filters)

        statement = (
            statement.order_by(Product.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )

        result = await self.db.execute(statement)
        count_result = await self.db.execute(count_statement)

        return list(result.scalars().all()), count_result.scalar_one()

    async def get_product_by_id(self, product_id: UUID) -> Product | None:
        result = await self.db.execute(select(Product).where(Product.id == product_id))

        return result.scalar_one_or_none()

    async def get_product_by_id_for_update(self, product_id: UUID) -> Product | None:
        result = await self.db.execute(
            select(Product).where(Product.id == product_id).with_for_update()
        )

        return result.scalar_one_or_none()

    async def get_product_by_slug(self, slug: str) -> Product | None:
        result = await self.db.execute(select(Product).where(Product.slug == slug))

        return result.scalar_one_or_none()

    async def get_product_by_sku(self, sku: str) -> Product | None:
        result = await self.db.execute(select(Product).where(Product.sku == sku))

        return result.scalar_one_or_none()

    async def add_product(self, product: Product) -> Product:
        self.db.add(product)
        await self.db.flush()
        return product
