from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_admin
from app.db.session import get_db
from app.modules.store_settings.repository import StoreSettingsRepository
from app.modules.store_settings.schemas import (
    StoreSettingsResponse,
    StoreSettingsUpdateRequest,
)
from app.modules.store_settings.service import StoreSettingsService
from app.modules.users.models import User

router = APIRouter(
    prefix="/admin/store-settings",
    tags=["admin-store-settings"],
    dependencies=[Depends(require_admin)],
)


def get_store_settings_service(
    db: AsyncSession = Depends(get_db),
) -> StoreSettingsService:
    return StoreSettingsService(StoreSettingsRepository(db))


@router.get("", response_model=StoreSettingsResponse)
async def get_admin_store_settings(
    service: StoreSettingsService = Depends(get_store_settings_service),
    _: User = Depends(require_admin),
) -> StoreSettingsResponse:
    settings = await service.get_store_settings()

    if settings is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Store settings not found",
        )

    return settings


@router.patch("", response_model=StoreSettingsResponse)
async def update_admin_store_settings(
    request: StoreSettingsUpdateRequest,
    db: AsyncSession = Depends(get_db),
    service: StoreSettingsService = Depends(get_store_settings_service),
    _: User = Depends(require_admin),
) -> StoreSettingsResponse:
    settings = await service.update_store_settings(request)

    if settings is None:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Store settings not found",
        )

    await db.commit()
    return settings
