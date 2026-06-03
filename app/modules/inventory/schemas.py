from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.modules.products.schemas import ProductResponse


class InventoryMovementResponse(BaseModel):
    id: UUID
    product_id: UUID
    product_name: str
    product_sku: str
    order_id: UUID | None
    movement_type: str
    quantity_delta: int
    stock_after: int
    reason: str | None
    created_at: datetime


class InventoryMovementListResponse(BaseModel):
    items: list[InventoryMovementResponse]
    total: int
    page: int
    page_size: int


class LowStockProductListResponse(BaseModel):
    items: list[ProductResponse]
    total: int
    page: int
    page_size: int


class InventoryAdjustmentRequest(BaseModel):
    product_id: UUID
    quantity_delta: int
    reason: str = Field(min_length=1, max_length=500)

    @field_validator("quantity_delta")
    @classmethod
    def reject_zero_delta(cls, value: int) -> int:
        if value == 0:
            raise ValueError("quantity_delta cannot be zero")

        return value
