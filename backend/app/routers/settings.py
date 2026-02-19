from fastapi import APIRouter

from app.schemas.settings import SettingsResponse, SettingsUpdate
from app.services.settings_service import settings_service

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", response_model=SettingsResponse)
async def get_settings():
    return settings_service.read_current()


@router.put("", response_model=SettingsResponse)
async def update_settings(body: SettingsUpdate):
    updates = body.model_dump(exclude_none=True)
    if updates:
        settings_service.write_updates(updates)
    return settings_service.read_current()
