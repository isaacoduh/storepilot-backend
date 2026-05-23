import asyncio
import sys
from decimal import Decimal
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from sqlalchemy.dialects.postgresql import insert

from app.db.session import SessionLocal
from app.modules.products.models import Product


PRODUCTS = [
    {
        "name": "Classic Tote Bag",
        "slug": "classic-tote-bag",
        "sku": "SP-TOTE-001",
        "description": "A durable everyday tote bag for errands, work, and weekend carry.",
        "price": Decimal("24.99"),
        "stock_quantity": 40,
        "low_stock_threshold": 5,
        "image_url": "https://placehold.co/800x800?text=Classic+Tote+Bag",
        "is_active": True,
    },
    {
        "name": "Ceramic Mug",
        "slug": "ceramic-mug",
        "sku": "SP-MUG-001",
        "description": "A clean ceramic mug for coffee, tea, and desk-side hydration.",
        "price": Decimal("14.99"),
        "stock_quantity": 60,
        "low_stock_threshold": 8,
        "image_url": "https://placehold.co/800x800?text=Ceramic+Mug",
        "is_active": True,
    },
    {
        "name": "Desk Mat",
        "slug": "desk-mat",
        "sku": "SP-MAT-001",
        "description": "A smooth desk mat that keeps your workspace tidy and comfortable.",
        "price": Decimal("34.99"),
        "stock_quantity": 25,
        "low_stock_threshold": 5,
        "image_url": "https://placehold.co/800x800?text=Desk+Mat",
        "is_active": True,
    },
    {
        "name": "Notebook Set",
        "slug": "notebook-set",
        "sku": "SP-NOTE-001",
        "description": "A three-pack notebook set for planning, sketching, and daily notes.",
        "price": Decimal("18.50"),
        "stock_quantity": 50,
        "low_stock_threshold": 6,
        "image_url": "https://placehold.co/800x800?text=Notebook+Set",
        "is_active": True,
    },
    {
        "name": "Hoodie",
        "slug": "hoodie",
        "sku": "SP-HOOD-001",
        "description": "A soft pullover hoodie for cool mornings and relaxed evenings.",
        "price": Decimal("54.99"),
        "stock_quantity": 20,
        "low_stock_threshold": 4,
        "image_url": "https://placehold.co/800x800?text=Hoodie",
        "is_active": True,
    },
    {
        "name": "Cap",
        "slug": "cap",
        "sku": "SP-CAP-001",
        "description": "A lightweight everyday cap with an adjustable back strap.",
        "price": Decimal("19.99"),
        "stock_quantity": 35,
        "low_stock_threshold": 5,
        "image_url": "https://placehold.co/800x800?text=Cap",
        "is_active": True,
    },
    {
        "name": "Water Bottle",
        "slug": "water-bottle",
        "sku": "SP-BOTTLE-001",
        "description": "A reusable water bottle for commutes, workouts, and daily carry.",
        "price": Decimal("22.00"),
        "stock_quantity": 45,
        "low_stock_threshold": 7,
        "image_url": "https://placehold.co/800x800?text=Water+Bottle",
        "is_active": True,
    },
    {
        "name": "Sticker Pack",
        "slug": "sticker-pack",
        "sku": "SP-STICKER-001",
        "description": "A playful sticker pack for laptops, notebooks, and packaging.",
        "price": Decimal("6.99"),
        "stock_quantity": 100,
        "low_stock_threshold": 10,
        "image_url": "https://placehold.co/800x800?text=Sticker+Pack",
        "is_active": True,
    },
]


async def seed_products() -> None:
    async with SessionLocal() as session:
        for product in PRODUCTS:
            statement = (
                insert(Product)
                .values(**product)
                .on_conflict_do_update(
                    index_elements=[Product.slug],
                    set_={
                        "name": product["name"],
                        "sku": product["sku"],
                        "description": product["description"],
                        "price": product["price"],
                        "stock_quantity": product["stock_quantity"],
                        "low_stock_threshold": product["low_stock_threshold"],
                        "image_url": product["image_url"],
                        "is_active": product["is_active"],
                    },
                )
            )
            await session.execute(statement)

        await session.commit()

    print(f"Seeded {len(PRODUCTS)} products.")


if __name__ == "__main__":
    asyncio.run(seed_products())
