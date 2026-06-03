import asyncio
import re
import sys
from decimal import Decimal
from pathlib import Path
from uuid import UUID

sys.path.append(str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.modules.categories.models import Category
from app.modules.products.models import Product
from app.modules.store_settings.models import StoreSettings
from app.modules.users.models import User
from app.modules.orders.models import Order, OrderItem



STORE_SETTINGS = {
    "store_name": "North & Field General Store",
    "support_email": "support@northandfield.local",
    "currency": "USD",
    "flat_shipping_fee": Decimal("4.99"),
    "free_shipping_threshold": Decimal("75.00"),
}

ADMIN_USER = {
    "email": "admin@storepilot.dev",
    "full_name": "StorePilot Admin",
    "phone": None,
    "role": "admin",
    "is_active": True,
}

CATEGORIES = [
    {
        "name": "Home Decor",
        "slug": "home-decor",
        "description": "Decorative pieces, accents, and soft furnishings for everyday homes.",
        "image_url": "https://placehold.co/1200x800?text=Home+Decor",
        "sort_order": 10,
        "is_active": True,
    },
    {
        "name": "Kitchen & Dining",
        "slug": "kitchen-dining",
        "description": "Durable kitchenware, tableware, and daily dining essentials.",
        "image_url": "https://placehold.co/1200x800?text=Kitchen+Dining",
        "sort_order": 20,
        "is_active": True,
    },
    {
        "name": "Bedding & Bath",
        "slug": "bedding-bath",
        "description": "Comfortable bedding, towels, and bathroom basics.",
        "image_url": "https://placehold.co/1200x800?text=Bedding+Bath",
        "sort_order": 30,
        "is_active": True,
    },
    {
        "name": "Storage & Organization",
        "slug": "storage-organization",
        "description": "Baskets, bins, shelving, and organizers for tidy spaces.",
        "image_url": "https://placehold.co/1200x800?text=Storage+Organization",
        "sort_order": 40,
        "is_active": True,
    },
    {
        "name": "Workspace",
        "slug": "workspace",
        "description": "Desk accessories, stationery, and focused work essentials.",
        "image_url": "https://placehold.co/1200x800?text=Workspace",
        "sort_order": 50,
        "is_active": True,
    },
    {
        "name": "Apparel",
        "slug": "apparel",
        "description": "Easy-wearing wardrobe staples for everyday use.",
        "image_url": "https://placehold.co/1200x800?text=Apparel",
        "sort_order": 60,
        "is_active": True,
    },
    {
        "name": "Footwear",
        "slug": "footwear",
        "description": "Casual footwear and practical shoe care essentials.",
        "image_url": "https://placehold.co/1200x800?text=Footwear",
        "sort_order": 70,
        "is_active": True,
    },
    {
        "name": "Bags & Travel",
        "slug": "bags-travel",
        "description": "Carry goods for errands, commuting, weekends, and travel.",
        "image_url": "https://placehold.co/1200x800?text=Bags+Travel",
        "sort_order": 80,
        "is_active": True,
    },
    {
        "name": "Accessories",
        "slug": "accessories",
        "description": "Small personal accessories and useful everyday extras.",
        "image_url": "https://placehold.co/1200x800?text=Accessories",
        "sort_order": 90,
        "is_active": True,
    },
    {
        "name": "Wellness",
        "slug": "wellness",
        "description": "Non-perishable wellness goods for routines and recovery.",
        "image_url": "https://placehold.co/1200x800?text=Wellness",
        "sort_order": 100,
        "is_active": True,
    },
    {
        "name": "Outdoor Living",
        "slug": "outdoor-living",
        "description": "Reusable outdoor goods for patios, picnics, and weekends.",
        "image_url": "https://placehold.co/1200x800?text=Outdoor+Living",
        "sort_order": 110,
        "is_active": True,
    },
    {
        "name": "Pet Essentials",
        "slug": "pet-essentials",
        "description": "Durable accessories and home goods for pets.",
        "image_url": "https://placehold.co/1200x800?text=Pet+Essentials",
        "sort_order": 120,
        "is_active": True,
    },
]

PRODUCT_NAMES_BY_CATEGORY = {
    "home-decor": [
        "Linen Cushion Cover",
        "Ceramic Table Vase",
        "Woven Throw Blanket",
        "Brass Picture Frame",
        "Cotton Area Rug",
        "Oak Wall Shelf",
        "Scented Candle Set",
        "Stoneware Planter",
        "Glass Hurricane Lantern",
        "Decorative Storage Tray",
    ],
    "kitchen-dining": [
        "Stone Ceramic Mug",
        "Bamboo Cutting Board",
        "Enamel Mixing Bowl",
        "Cotton Apron",
        "Glass Storage Jar",
        "Stainless Serving Spoon",
        "Linen Napkin Set",
        "Ceramic Dinner Plate",
        "Acacia Salad Bowl",
        "Insulated Water Bottle",
    ],
    "bedding-bath": [
        "Cotton Bath Towel",
        "Waffle Hand Towel",
        "Percale Pillowcase Set",
        "Quilted Bed Throw",
        "Linen Duvet Cover",
        "Memory Foam Bath Mat",
        "Shower Curtain",
        "Laundry Hamper",
        "Cotton Sheet Set",
        "Spa Robe",
    ],
    "storage-organization": [
        "Canvas Storage Bin",
        "Rattan Basket",
        "Modular Drawer Organizer",
        "Stackable Shoe Rack",
        "Underbed Storage Bag",
        "Wire Pantry Basket",
        "Closet Divider Set",
        "Desktop File Box",
        "Label Holder Pack",
        "Foldable Crate",
    ],
    "workspace": [
        "Walnut Monitor Stand",
        "Desk Mat",
        "Notebook Set",
        "Metal Pen Cup",
        "Cable Organizer",
        "Weekly Planner",
        "Task Pad",
        "Laptop Sleeve",
        "Adjustable Book Stand",
        "Cork Desk Board",
    ],
    "apparel": [
        "Organic Cotton Hoodie",
        "Everyday Crewneck Tee",
        "Canvas Work Jacket",
        "Ribbed Beanie",
        "Fleece Sweatpants",
        "Oxford Button Shirt",
        "Cotton Overshirt",
        "Relaxed Chino",
        "Lightweight Cardigan",
        "Merino Sock Pack",
    ],
    "footwear": [
        "Canvas Low Sneaker",
        "Leather Slide Sandal",
        "Wool House Slipper",
        "Suede Moccasin",
        "Rain Boot",
        "Everyday Insole",
        "Sneaker Cleaning Kit",
        "Cotton Lace Set",
        "Travel Shoe Bag",
        "Boot Brush",
    ],
    "bags-travel": [
        "Classic Tote Bag",
        "Canvas Weekend Bag",
        "Packing Cube Set",
        "Laptop Backpack",
        "Crossbody Sling",
        "Travel Dopp Kit",
        "Foldable Market Bag",
        "Passport Wallet",
        "Garment Bag",
        "Luggage Tag Set",
    ],
    "accessories": [
        "Leather Card Holder",
        "Cotton Bandana",
        "Key Clip",
        "Enamel Pin Set",
        "Sticker Pack",
        "Phone Stand",
        "Sunglasses Case",
        "Woven Belt",
        "Travel Umbrella",
        "Canvas Pouch",
    ],
    "wellness": [
        "Yoga Mat",
        "Cork Massage Ball",
        "Resistance Band Set",
        "Meditation Cushion",
        "Foam Roller",
        "Aromatherapy Diffuser",
        "Sleep Mask",
        "Reusable Heat Pack",
        "Journal Prompt Cards",
        "Dry Brush",
    ],
    "outdoor-living": [
        "Picnic Blanket",
        "Camp Mug",
        "Folding Chair",
        "Outdoor Lantern",
        "Garden Tool Set",
        "Patio Cushion",
        "Cooler Tote",
        "Reusable Picnic Plate Set",
        "Hammock Strap Set",
        "Weatherproof Storage Box",
    ],
    "pet-essentials": [
        "Ceramic Pet Bowl",
        "Cotton Rope Toy",
        "Canvas Pet Bed",
        "Adjustable Pet Collar",
        "Leash Hook",
        "Treat Jar",
        "Pet Travel Mat",
        "Grooming Brush",
        "Waste Bag Holder",
        "Pet Blanket",
    ],
}


def slugify(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-")


def product_price(category_index: int, product_index: int) -> Decimal:
    base = Decimal("9.99") + Decimal(category_index * 4)
    increment = Decimal(product_index * 3)
    return (base + increment).quantize(Decimal("0.01"))


def product_stock(category_index: int, product_index: int) -> int:
    return 18 + ((category_index + 1) * (product_index + 3)) % 85


def build_products() -> list[dict]:
    products = []

    for category_index, category in enumerate(CATEGORIES):
        category_slug = category["slug"]
        names = PRODUCT_NAMES_BY_CATEGORY[category_slug]

        for product_index, name in enumerate(names):
            slug = slugify(name)
            sku = f"NF-{category_slug.upper().replace('-', '')[:5]}-{product_index + 1:03d}"
            price = product_price(category_index, product_index)
            compare_at_price = price + Decimal("8.00") if product_index in {1, 4, 7} else None

            products.append(
                {
                    "name": name,
                    "slug": slug,
                    "sku": sku,
                    "description": (
                        f"{name} from North & Field, selected for practical daily use "
                        f"across home, personal, and lifestyle routines."
                    ),
                    "short_description": f"Practical everyday {category['name'].lower()} essential.",
                    "price": price,
                    "compare_at_price": compare_at_price,
                    "currency": "USD",
                    "stock_quantity": product_stock(category_index, product_index),
                    "low_stock_threshold": 8,
                    "image_url": f"https://placehold.co/800x800?text={name.replace(' ', '+')}",
                    "unit": "each",
                    "is_active": True,
                    "category_slug": category_slug,
                }
            )

    return products


def build_users() -> list[dict]:
    users = []

    for index in range(1, 1001):
        users.append(
            {
                "email": f"customer{index:04d}@example.test",
                "full_name": f"Customer {index:04d}",
                "phone": None,
                "role": "customer",
                "is_active": True,
            }
        )

    return users


PRODUCTS = build_products()
USERS = build_users()


async def seed_categories(session) -> dict[str, UUID]:
    category_ids: dict[str, UUID] = {}

    for category in CATEGORIES:
        statement = (
            insert(Category)
            .values(**category)
            .on_conflict_do_update(
                index_elements=[Category.slug],
                set_={
                    "name": category["name"],
                    "description": category["description"],
                    "image_url": category["image_url"],
                    "sort_order": category["sort_order"],
                    "is_active": category["is_active"],
                },
            )
            .returning(Category.id)
        )
        category_ids[category["slug"]] = (await session.execute(statement)).scalar_one()

    return category_ids


async def seed_products(session, category_ids: dict[str, UUID]) -> None:
    for product in PRODUCTS:
        category_slug = product["category_slug"]
        product_payload = {
            key: value
            for key, value in product.items()
            if key != "category_slug"
        }

        product_values = {
            **product_payload,
            "category_id": category_ids[category_slug],
        }

        statement = (
            insert(Product)
            .values(**product_values)
            .on_conflict_do_update(
                index_elements=[Product.slug],
                set_={
                    "name": product_values["name"],
                    "sku": product_values["sku"],
                    "description": product_values["description"],
                    "short_description": product_values["short_description"],
                    "price": product_values["price"],
                    "compare_at_price": product_values["compare_at_price"],
                    "currency": product_values["currency"],
                    "stock_quantity": product_values["stock_quantity"],
                    "low_stock_threshold": product_values["low_stock_threshold"],
                    "image_url": product_values["image_url"],
                    "unit": product_values["unit"],
                    "is_active": product_values["is_active"],
                    "category_id": product_values["category_id"],
                },
            )
        )
        await session.execute(statement)


async def seed_users(session) -> None:
    for user in USERS:
        statement = (
            insert(User)
            .values(**user)
            .on_conflict_do_update(
                index_elements=[User.email],
                set_={
                    "full_name": user["full_name"],
                    "phone": user["phone"],
                    "role": user["role"],
                    "is_active": user["is_active"],
                },
            )
        )
        await session.execute(statement)


async def seed_admin_user(session) -> None:
    admin_password_hash = hash_password("changeme123")
    statement = (
        insert(User)
        .values(
            **ADMIN_USER,
            password_hash=admin_password_hash,
        )
        .on_conflict_do_update(
            index_elements=[User.email],
            set_={
                "full_name": ADMIN_USER["full_name"],
                "phone": ADMIN_USER["phone"],
                "password_hash": admin_password_hash,
                "role": ADMIN_USER["role"],
                "is_active": ADMIN_USER["is_active"],
            },
        )
    )
    await session.execute(statement)


async def seed_store_settings(session) -> None:
    existing_settings_id = await session.scalar(select(StoreSettings.id))

    if existing_settings_id is None:
        session.add(StoreSettings(**STORE_SETTINGS))
        return

    await session.execute(
        update(StoreSettings)
        .where(StoreSettings.id == existing_settings_id)
        .values(**STORE_SETTINGS)
    )


async def seed() -> None:
    async with SessionLocal() as session:
        category_ids = await seed_categories(session)
        await seed_products(session, category_ids)
        await seed_users(session)
        await seed_admin_user(session)
        await seed_store_settings(session)
        await session.commit()

    print(f"Seeded {len(CATEGORIES)} categories.")
    print(f"Seeded {len(PRODUCTS)} products.")
    print(f"Seeded {len(USERS)} users.")
    print("Seeded admin user: admin@storepilot.dev / changeme123")
    print("Seeded store settings.")


if __name__ == "__main__":
    asyncio.run(seed())
