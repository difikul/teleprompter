import json

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth import get_current_user
from ..db import get_db
from ..models import User, UserConfig
from ..schemas import ConfigIn, ConfigOut
from ..seed import DEFAULT_CONFIG


router = APIRouter(prefix="/api/config", tags=["config"])


async def _load_config(db: AsyncSession, user_id: int) -> dict:
    result = await db.execute(select(UserConfig).where(UserConfig.user_id == user_id))
    row = result.scalar_one_or_none()
    if row is None:
        return dict(DEFAULT_CONFIG)
    try:
        data = json.loads(row.config or "{}")
        if not isinstance(data, dict):
            return dict(DEFAULT_CONFIG)
        return data
    except json.JSONDecodeError:
        return dict(DEFAULT_CONFIG)


@router.get("", response_model=ConfigOut)
async def get_config(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConfigOut:
    stored = await _load_config(db, user.id)
    merged = {**DEFAULT_CONFIG, **stored, "last_script_id": user.last_script_id}
    return ConfigOut(**merged)


@router.put("", response_model=ConfigOut)
async def update_config(
    payload: ConfigIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConfigOut:
    new_values = payload.to_storage()
    last_script_id = new_values.pop("last_script_id", None)

    existing = await db.execute(select(UserConfig).where(UserConfig.user_id == user.id))
    row = existing.scalar_one_or_none()

    current = {}
    if row is not None:
        try:
            current = json.loads(row.config or "{}")
            if not isinstance(current, dict):
                current = {}
        except json.JSONDecodeError:
            current = {}

    merged = {**current, **new_values}
    serialized = json.dumps(merged)

    if row is None:
        row = UserConfig(user_id=user.id, config=serialized)
        db.add(row)
    else:
        row.config = serialized

    if last_script_id is not None:
        user.last_script_id = last_script_id

    await db.commit()

    final = {**DEFAULT_CONFIG, **merged, "last_script_id": user.last_script_id}
    return ConfigOut(**final)
