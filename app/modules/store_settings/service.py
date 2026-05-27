from app.modules.store_settings.models import StoreSettings
from app.modules.store_settings.repository import StoreSettingsRepository


class StoreSettingsService:
    def __init__(self, repository: StoreSettingsRepository) -> None:
        self.repository = repository

    async def get_store_settings(self) -> StoreSettings | None:
        return await self.repository.get_store_settings()
