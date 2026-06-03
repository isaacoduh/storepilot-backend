from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class StoreSettingsResponse(BaseModel):
    id: UUID
    store_name: str
    support_email: str
    currency: str
    flat_shipping_fee: Decimal = Field(decimal_places=2)
    free_shipping_threshold: Decimal | None = Field(default=None, decimal_places=2)
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StoreSettingsUpdateRequest(BaseModel):
    store_name: str | None = Field(default=None, min_length=1, max_length=255)
    support_email: EmailStr | None = None
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    flat_shipping_fee: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    free_shipping_threshold: Decimal | None = Field(default=None, ge=0, decimal_places=2)

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        return value.upper() if value is not None else None
