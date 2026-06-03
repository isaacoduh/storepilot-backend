from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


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


class AdminProductListResponse(BaseModel):
    items: list[ProductResponse]
    total: int
    page: int
    page_size: int


class ProductCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    slug: str = Field(min_length=1, max_length=255)
    sku: str = Field(min_length=1, max_length=100)
    description: str | None = None
    short_description: str | None = None
    price: Decimal = Field(ge=0, decimal_places=2)
    compare_at_price: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    stock_quantity: int = Field(default=0, ge=0)
    low_stock_threshold: int = Field(default=5, ge=0)
    image_url: str | None = None
    unit: str = Field(default="each", min_length=1, max_length=50)
    category_id: UUID
    is_active: bool = True

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        return value.upper()


class ProductUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    slug: str | None = Field(default=None, min_length=1, max_length=255)
    sku: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    short_description: str | None = None
    price: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    compare_at_price: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    stock_quantity: int | None = Field(default=None, ge=0)
    low_stock_threshold: int | None = Field(default=None, ge=0)
    image_url: str | None = None
    unit: str | None = Field(default=None, min_length=1, max_length=50)
    category_id: UUID | None = None
    is_active: bool | None = None

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        return value.upper() if value is not None else None


class ProductStatusRequest(BaseModel):
    is_active: bool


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
