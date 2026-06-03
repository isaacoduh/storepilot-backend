from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class OrderItemResponse(BaseModel):
    product_id: UUID | None
    product_name: str
    product_sku: str
    quantity: int
    unit_price: Decimal = Field(decimal_places=2)
    line_total: Decimal = Field(decimal_places=2)


class OrderResponse(BaseModel):
    order_id: UUID
    order_number: str
    status: str
    payment_status: str
    customer_email: str
    shipping_address: dict
    currency: str
    subtotal: Decimal = Field(decimal_places=2)
    discount_total: Decimal = Field(decimal_places=2)
    shipping_total: Decimal = Field(decimal_places=2)
    tax_total: Decimal = Field(decimal_places=2)
    grand_total: Decimal = Field(decimal_places=2)
    items: list[OrderItemResponse]
