from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

class CategoryResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    description: str | None
    image_url: str | None
    sort_order: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)