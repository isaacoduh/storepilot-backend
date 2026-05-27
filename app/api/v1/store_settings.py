from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.store_settings.repository import StoreSettingsRepository
from app.modules.store_settings.schemas import StoreSettingsResponse
from app.modules.store_settings.service import StoreSettingsService

router = APIRouter(prefix="/store-settings", tags=["store-settings"])


def get_store_settings_service(
    db: AsyncSession = Depends(get_db),
) -> StoreSettingsService:
    repository = StoreSettingsRepository(db)
    return StoreSettingsService(repository)


@router.get("", response_model=StoreSettingsResponse)
async def get_store_settings(
    service: StoreSettingsService = Depends(get_store_settings_service),
) -> StoreSettingsResponse:
    settings = await service.get_store_settings()

    if settings is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Store settings not found",
        )

    return settings
