import re

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth import get_current_user
from ..db import get_db
from ..models import Folder, Script, User
from ..schemas import ScriptCreateIn, ScriptOut, ScriptSummary, ScriptUpdateIn


router = APIRouter(prefix="/api/scripts", tags=["scripts"])


_WORD_RE = re.compile(r"\S+")
_HINT_RE = re.compile(r"\[[^\]]+\]")
_CUE_RE = re.compile(r"^\{\{CUE:.*?\}\}$", re.MULTILINE)


def _word_count(content: str) -> int:
    stripped = _CUE_RE.sub("", content)
    stripped = _HINT_RE.sub("", stripped)
    return len(_WORD_RE.findall(stripped))


async def _assert_folder_owned(db: AsyncSession, user: User, folder_id: int | None) -> None:
    if folder_id is None:
        return
    result = await db.execute(select(Folder).where(Folder.id == folder_id, Folder.user_id == user.id))
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Folder not found")


async def _get_owned_script(db: AsyncSession, user: User, script_id: int, include_deleted: bool = False) -> Script:
    conditions = [Script.id == script_id, Script.user_id == user.id]
    if not include_deleted:
        conditions.append(Script.deleted_at.is_(None))
    result = await db.execute(select(Script).where(and_(*conditions)))
    script = result.scalar_one_or_none()
    if script is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Script not found")
    return script


@router.get("", response_model=list[ScriptSummary])
async def list_scripts(
    folder_id: int | None = Query(default=None),
    q: str | None = Query(default=None, max_length=200),
    include_deleted: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ScriptSummary]:
    conditions = [Script.user_id == user.id]
    if not include_deleted:
        conditions.append(Script.deleted_at.is_(None))
    else:
        conditions.append(Script.deleted_at.is_not(None))
    if folder_id is not None:
        conditions.append(Script.folder_id == folder_id)
    if q:
        like = f"%{q}%"
        conditions.append(or_(Script.title.ilike(like), Script.content.ilike(like)))

    result = await db.execute(
        select(Script).where(and_(*conditions)).order_by(Script.updated_at.desc())
    )
    scripts = result.scalars().all()
    return [
        ScriptSummary(
            id=s.id,
            title=s.title,
            folder_id=s.folder_id,
            updated_at=s.updated_at,
            word_count=_word_count(s.content),
        )
        for s in scripts
    ]


@router.post("", response_model=ScriptOut, status_code=status.HTTP_201_CREATED)
async def create_script(
    payload: ScriptCreateIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Script:
    await _assert_folder_owned(db, user, payload.folder_id)
    script = Script(
        user_id=user.id,
        folder_id=payload.folder_id,
        title=payload.title,
        content=payload.content,
    )
    db.add(script)
    await db.commit()
    await db.refresh(script)
    return script


@router.get("/{script_id}", response_model=ScriptOut)
async def get_script(
    script_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Script:
    return await _get_owned_script(db, user, script_id)


@router.patch("/{script_id}", response_model=ScriptOut)
async def update_script(
    script_id: int,
    payload: ScriptUpdateIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Script:
    script = await _get_owned_script(db, user, script_id)

    if payload.title is not None:
        script.title = payload.title
    if payload.content is not None:
        script.content = payload.content
    if payload.clear_folder:
        script.folder_id = None
    elif payload.folder_id is not None:
        await _assert_folder_owned(db, user, payload.folder_id)
        script.folder_id = payload.folder_id

    await db.commit()
    await db.refresh(script)
    return script


@router.delete("/{script_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_script(
    script_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    from datetime import datetime, timezone

    script = await _get_owned_script(db, user, script_id)
    script.deleted_at = datetime.now(timezone.utc)
    if user.last_script_id == script.id:
        user.last_script_id = None
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{script_id}/restore", response_model=ScriptOut)
async def restore_script(
    script_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Script:
    script = await _get_owned_script(db, user, script_id, include_deleted=True)
    if script.deleted_at is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Script is not deleted")
    script.deleted_at = None
    await db.commit()
    await db.refresh(script)
    return script
