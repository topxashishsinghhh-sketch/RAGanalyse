"""Folder endpoints."""
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.dependencies import get_db, get_current_active_user
from app.models.folder import Folder, FolderNotice
from app.models.user import User
from app.models.notice import Notice
from app.schemas.folder import FolderCreate, FolderUpdate, FolderResponse, FolderNoticeCreate
from app.schemas.common import PaginatedResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse[FolderResponse])
async def list_folders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    parent_folder_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """List current user's folders."""
    query = select(Folder).where(
        Folder.user_id == current_user.id,
        Folder.parent_folder_id == parent_folder_id,
    )

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(Folder.name)
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    folders = result.scalars().all()

    # Add notice counts
    folder_ids = [f.id for f in folders]
    if folder_ids:
        count_result = await db.execute(
            select(FolderNotice.folder_id, func.count(FolderNotice.notice_id))
            .where(FolderNotice.folder_id.in_(folder_ids))
            .group_by(FolderNotice.folder_id)
        )
        notice_counts = {row[0]: row[1] for row in count_result.all()}
    else:
        notice_counts = {}

    items = []
    for folder in folders:
        item = FolderResponse.model_validate(folder)
        item.notice_count = notice_counts.get(folder.id, 0)
        items.append(item)

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1,
    )


@router.get("/tree", response_model=List[FolderResponse])
async def get_folder_tree(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get full folder tree for current user."""
    result = await db.execute(
        select(Folder).where(Folder.user_id == current_user.id).order_by(Folder.name)
    )
    folders = result.scalars().all()

    # Build tree
    folder_map = {f.id: FolderResponse.model_validate(f) for f in folders}
    for folder in folders:
        folder_map[folder.id].notice_count = 0  # Will be updated below

    # Get notice counts
    folder_ids = [f.id for f in folders]
    if folder_ids:
        count_result = await db.execute(
            select(FolderNotice.folder_id, func.count(FolderNotice.notice_id))
            .where(FolderNotice.folder_id.in_(folder_ids))
            .group_by(FolderNotice.folder_id)
        )
        notice_counts = {row[0]: row[1] for row in count_result.all()}
        for fid, count in notice_counts.items():
            folder_map[fid].notice_count = count

    # Build hierarchy
    root_folders = []
    for folder in folders:
        response = folder_map[folder.id]
        if folder.parent_folder_id:
            parent = folder_map.get(folder.parent_folder_id)
            if parent:
                parent.sub_folders.append(response)
        else:
            root_folders.append(response)

    return root_folders


@router.post("", response_model=FolderResponse, status_code=status.HTTP_201_CREATED)
async def create_folder(
    folder_data: FolderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Create a new folder."""
    if folder_data.parent_folder_id:
        # Verify parent exists and belongs to user
        result = await db.execute(
            select(Folder).where(
                Folder.id == folder_data.parent_folder_id,
                Folder.user_id == current_user.id,
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Parent folder not found")

    folder = Folder(
        user_id=current_user.id,
        name=folder_data.name,
        description=folder_data.description,
        color=folder_data.color,
        parent_folder_id=folder_data.parent_folder_id,
    )
    db.add(folder)
    await db.commit()
    await db.refresh(folder)
    return FolderResponse.model_validate(folder)


@router.get("/{folder_id}", response_model=FolderResponse)
async def get_folder(
    folder_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get folder by ID with notices."""
    result = await db.execute(
        select(Folder)
        .options(selectinload(Folder.notice_links).selectinload(FolderNotice.notice))
        .where(Folder.id == folder_id, Folder.user_id == current_user.id)
    )
    folder = result.scalar_one_or_none()
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")

    response = FolderResponse.model_validate(folder)
    response.notices = [fn.notice for fn in folder.notice_links]
    response.notice_count = len(folder.notice_links)
    return response


@router.patch("/{folder_id}", response_model=FolderResponse)
async def update_folder(
    folder_id: UUID,
    folder_data: FolderUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Update folder."""
    result = await db.execute(
        select(Folder).where(Folder.id == folder_id, Folder.user_id == current_user.id)
    )
    folder = result.scalar_one_or_none()
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")

    # Verify parent if changing
    if folder_data.parent_folder_id and folder_data.parent_folder_id != folder.parent_folder_id:
        # Prevent circular reference
        if folder_data.parent_folder_id == folder_id:
            raise HTTPException(status_code=400, detail="Cannot make folder its own parent")
        # Check if new parent is a descendant
        current = folder_data.parent_folder_id
        while current:
            if current == folder_id:
                raise HTTPException(status_code=400, detail="Cannot move folder under its own descendant")
            parent_result = await db.execute(select(Folder).where(Folder.id == current))
            parent = parent_result.scalar_one_or_none()
            current = parent.parent_folder_id if parent else None

        # Verify parent belongs to user
        result = await db.execute(
            select(Folder).where(Folder.id == folder_data.parent_folder_id, Folder.user_id == current_user.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Parent folder not found")

    update_data = folder_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(folder, field, value)

    await db.commit()
    await db.refresh(folder)
    return FolderResponse.model_validate(folder)


@router.post("/{folder_id}/notices", status_code=status.HTTP_201_CREATED)
async def add_notice_to_folder(
    folder_id: UUID,
    notice_data: FolderNoticeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Add notice to folder."""
    # Verify folder
    result = await db.execute(
        select(Folder).where(Folder.id == folder_id, Folder.user_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Folder not found")

    # Verify notice
    result = await db.execute(select(Notice).where(Notice.id == notice_data.notice_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Notice not found")

    # Check if already in folder
    from app.models.folder import FolderNotice
    result = await db.execute(
        select(FolderNotice).where(
            FolderNotice.folder_id == folder_id,
            FolderNotice.notice_id == notice_data.notice_id,
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Notice already in folder")

    link = FolderNotice(folder_id=folder_id, notice_id=notice_data.notice_id)
    db.add(link)
    await db.commit()
    return {"message": "Notice added to folder"}


@router.delete("/{folder_id}/notices/{notice_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_notice_from_folder(
    folder_id: UUID,
    notice_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Remove notice from folder."""
    result = await db.execute(
        select(FolderNotice).where(
            FolderNotice.folder_id == folder_id,
            FolderNotice.notice_id == notice_id,
        )
    )
    link = result.scalar_one_or_none()
    if not link:
        raise HTTPException(status_code=404, detail="Notice not in folder")

    # Verify folder ownership
    folder_result = await db.execute(
        select(Folder).where(Folder.id == folder_id, Folder.user_id == current_user.id)
    )
    if not folder_result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Not your folder")

    await db.delete(link)
    await db.commit()


@router.delete("/{folder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_folder(
    folder_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Delete folder (and all sub-folders and notice links)."""
    result = await db.execute(
        select(Folder).where(Folder.id == folder_id, Folder.user_id == current_user.id)
    )
    folder = result.scalar_one_or_none()
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")

    await db.delete(folder)
    await db.commit()