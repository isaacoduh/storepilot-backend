from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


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
