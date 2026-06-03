from fastapi import APIRouter

from app.api.v1.admin_categories import router as admin_categories_router
from app.api.v1.admin_dashboard import router as admin_dashboard_router
from app.api.v1.admin_inventory import router as admin_inventory_router
from app.api.v1.admin_orders import router as admin_orders_router
from app.api.v1.admin_products import router as admin_products_router
from app.api.v1.admin_store_settings import router as admin_store_settings_router
from app.api.v1.auth import router as auth_router
from app.api.v1.health import router as health_router
from app.api.v1.products import router as products_router
from app.api.v1.categories import router as categories_router
from app.api.v1.store_settings import router as store_settings_router
from app.api.v1.checkout import router as checkout_router
from app.api.v1.orders import router as orders_router
from app.api.v1.webhooks import router as webhooks_router




api_router = APIRouter()
api_router.include_router(health_router, prefix="/v1", tags=["health"])
api_router.include_router(auth_router, prefix="/v1")
api_router.include_router(products_router, prefix="/v1")
api_router.include_router(categories_router, prefix="/v1")
api_router.include_router(store_settings_router, prefix="/v1")
api_router.include_router(checkout_router, prefix="/v1")
api_router.include_router(orders_router, prefix="/v1")
api_router.include_router(webhooks_router, prefix="/v1")
api_router.include_router(admin_dashboard_router, prefix="/v1")
api_router.include_router(admin_inventory_router, prefix="/v1")
api_router.include_router(admin_products_router, prefix="/v1")
api_router.include_router(admin_categories_router, prefix="/v1")
api_router.include_router(admin_orders_router, prefix="/v1")
api_router.include_router(admin_store_settings_router, prefix="/v1")
