from app.modules.store_settings.models import StoreSettings
from app.modules.store_settings.repository import StoreSettingsRepository
from app.modules.store_settings.schemas import StoreSettingsUpdateRequest


class StoreSettingsService:
    def __init__(self, repository: StoreSettingsRepository) -> None:
        self.repository = repository

    async def get_store_settings(self) -> StoreSettings | None:
        return await self.repository.get_store_settings()

    async def update_store_settings(
        self,
        request: StoreSettingsUpdateRequest,
    ) -> StoreSettings | None:
        settings = await self.repository.get_store_settings_for_update()

        if settings is None:
            return None

        for field, value in request.model_dump(exclude_unset=True).items():
            setattr(settings, field, value)

        return settings
