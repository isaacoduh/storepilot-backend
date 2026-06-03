from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class DashboardRecentOrder(BaseModel):
    order_id: UUID
    order_number: str
    customer_email: str
    customer_name: str | None
    status: str
    payment_status: str
    grand_total: Decimal = Field(decimal_places=2)
    currency: str
    created_at: datetime


class DashboardTopProduct(BaseModel):
    product_id: UUID | None
    product_name: str
    product_sku: str
    quantity_sold: int
    revenue: Decimal = Field(decimal_places=2)


class AdminDashboardResponse(BaseModel):
    total_revenue: Decimal = Field(decimal_places=2)
    paid_order_count: int
    pending_order_count: int
    cancelled_order_count: int
    low_stock_product_count: int
    active_product_count: int
    recent_orders: list[DashboardRecentOrder]
    top_products: list[DashboardTopProduct]
