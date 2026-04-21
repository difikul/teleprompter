from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from ..auth import get_current_user
from ..db import get_db
from ..models import Folder, User
from ..schemas import FolderCreateIn, FolderOut, FolderUpdateIn


router = APIRouter(prefix="/api/folders", tags=["folders"])


async def _get_owned_folder(db: AsyncSession, user: User, folder_id: int) -> Folder:
    result = await db.execute(
        select(Folder).where(and_(Folder.id == folder_id, Folder.user_id == user.id))
    )
    folder = result.scalar_one_or_none()
    if folder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Folder not found")
    return folder


@router.get("", response_model=list[FolderOut])
async def list_folders(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[Folder]:
    result = await db.execute(
        select(Folder).where(Folder.user_id == user.id).order_by(Folder.name_lower)
    )
    return list(result.scalars().all())


@router.post("", response_model=FolderOut, status_code=status.HTTP_201_CREATED)
async def create_folder(
    payload: FolderCreateIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Folder:
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Folder name cannot be empty")
    folder = Folder(user_id=user.id, name=name, name_lower=name.lower())
    db.add(folder)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Folder with this name already exists")
    await db.refresh(folder)
    return folder


@router.patch("/{folder_id}", response_model=FolderOut)
async def rename_folder(
    folder_id: int,
    payload: FolderUpdateIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Folder:
    folder = await _get_owned_folder(db, user, folder_id)
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Folder name cannot be empty")
    folder.name = name
    folder.name_lower = name.lower()
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Folder with this name already exists")
    await db.refresh(folder)
    return folder


@router.delete("/{folder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_folder(
    folder_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    folder = await _get_owned_folder(db, user, folder_id)
    await db.delete(folder)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
