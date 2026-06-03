from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProductResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    sku: str
    description: str | None
    short_description: str | None
    price: Decimal = Field(decimal_places=2)
    compare_at_price: Decimal | None = Field(default=None, decimal_places=2)
    currency: str
    stock_quantity: int
    low_stock_threshold: int
    image_url: str | None
    unit: str
    is_active: bool
    category_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ProductLookupRequest(BaseModel):
    product_ids: list[UUID] = Field(min_length=1)


class ProductLookupResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    sku: str
    price: Decimal = Field(decimal_places=2)
    currency: str
    stock_quantity: int
    image_url: str | None
    is_active: bool
    unit: str

    model_config = ConfigDict(from_attributes=True)
