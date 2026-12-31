"""Tag endpoints."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.dependencies import get_db, get_current_active_user
from app.models.tag import Tag, NoticeTag
from app.models.user import User
from app.models.notice import Notice
from app.schemas.tag import TagCreate, TagUpdate, TagResponse, NoticeTagCreate
from app.schemas.common import PaginatedResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse[TagResponse])
async def list_tags(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """List current user's tags."""
    query = select(Tag).where(Tag.user_id == current_user.id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(Tag.name)
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    tags = result.scalars().all()

    # Add notice counts
    tag_ids = [t.id for t in tags]
    if tag_ids:
        count_result = await db.execute(
            select(NoticeTag.tag_id, func.count(NoticeTag.notice_id))
            .where(NoticeTag.tag_id.in_(tag_ids))
            .group_by(NoticeTag.tag_id)
        )
        notice_counts = {row[0]: row[1] for row in count_result.all()}
    else:
        notice_counts = {}

    items = []
    for tag in tags:
        item = TagResponse.model_validate(tag)
        item.notice_count = notice_counts.get(tag.id, 0)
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


@router.post("", response_model=TagResponse, status_code=status.HTTP_201_CREATED)
async def create_tag(
    tag_data: TagCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Create a new tag."""
    # Check if tag name already exists for user
    result = await db.execute(
        select(Tag).where(Tag.user_id == current_user.id, Tag.name == tag_data.name)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Tag with this name already exists")

    tag = Tag(
        user_id=current_user.id,
        name=tag_data.name,
        color=tag_data.color,
    )
    db.add(tag)
    await db.commit()
    await db.refresh(tag)
    return TagResponse.model_validate(tag)


@router.get("/{tag_id}", response_model=TagResponse)
async def get_tag(
    tag_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get tag by ID."""
    result = await db.execute(
        select(Tag).where(Tag.id == tag_id, Tag.user_id == current_user.id)
    )
    tag = result.scalar_one_or_none()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")

    response = TagResponse.model_validate(tag)
    # Add notice count
    count_result = await db.execute(
        select(func.count(NoticeTag.notice_id)).where(NoticeTag.tag_id == tag_id)
    )
    response.notice_count = count_result.scalar() or 0
    return response


@router.patch("/{tag_id}", response_model=TagResponse)
async def update_tag(
    tag_id: UUID,
    tag_data: TagUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Update tag."""
    result = await db.execute(
        select(Tag).where(Tag.id == tag_id, Tag.user_id == current_user.id)
    )
    tag = result.scalar_one_or_none()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")

    update_data = tag_data.model_dump(exclude_unset=True)

    # Check name uniqueness
    if "name" in update_data:
        result = await db.execute(
            select(Tag).where(
                Tag.user_id == current_user.id,
                Tag.name == update_data["name"],
                Tag.id != tag_id,
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Tag with this name already exists")

    for field, value in update_data.items():
        setattr(tag, field, value)

    await db.commit()
    await db.refresh(tag)
    return TagResponse.model_validate(tag)


@router.post("/{tag_id}/notices", status_code=status.HTTP_201_CREATED)
async def add_notice_to_tag(
    tag_id: UUID,
    notice_data: NoticeTagCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Add notice to tag."""
    # Verify tag ownership
    result = await db.execute(
        select(Tag).where(Tag.id == tag_id, Tag.user_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Tag not found")

    # Verify notice
    result = await db.execute(select(Notice).where(Notice.id == notice_data.notice_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Notice not found")

    # Check if already tagged
    result = await db.execute(
        select(NoticeTag).where(
            NoticeTag.tag_id == tag_id,
            NoticeTag.notice_id == notice_data.notice_id,
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Notice already has this tag")

    link = NoticeTag(tag_id=tag_id, notice_id=notice_data.notice_id)
    db.add(link)
    await db.commit()
    return {"message": "Notice tagged"}


@router.delete("/{tag_id}/notices/{notice_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_notice_from_tag(
    tag_id: UUID,
    notice_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Remove notice from tag."""
    # Verify tag ownership
    result = await db.execute(
        select(Tag).where(Tag.id == tag_id, Tag.user_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Tag not found")

    result = await db.execute(
        select(NoticeTag).where(
            NoticeTag.tag_id == tag_id,
            NoticeTag.notice_id == notice_id,
        )
    )
    link = result.scalar_one_or_none()
    if not link:
        raise HTTPException(status_code=404, detail="Notice not tagged")

    await db.delete(link)
    await db.commit()


@router.delete("/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tag(
    tag_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Delete tag."""
    result = await db.execute(
        select(Tag).where(Tag.id == tag_id, Tag.user_id == current_user.id)
    )
    tag = result.scalar_one_or_none()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")

    await db.delete(tag)
    await db.commit()