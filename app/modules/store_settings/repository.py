from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.store_settings.models import StoreSettings


class StoreSettingsRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_store_settings(self) -> StoreSettings | None:
        result = await self.db.execute(
            select(StoreSettings).order_by(StoreSettings.created_at.asc())
        )

        return result.scalars().first()

    async def get_store_settings_for_update(self) -> StoreSettings | None:
        result = await self.db.execute(
            select(StoreSettings)
            .order_by(StoreSettings.created_at.asc())
            .with_for_update()
        )

        return result.scalars().first()
