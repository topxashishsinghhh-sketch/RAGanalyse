"""Section endpoints."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.dependencies import require_admin, get_db, get_current_active_user
from app.models.college_structure import Section, Semester
from app.models.user import User
from app.schemas.college_structure import (
    SectionCreate,
    SectionUpdate,
    SectionResponse,
)
from app.schemas.common import PaginatedResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse[SectionResponse])
async def list_sections(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    semester_id: UUID | None = None,
    is_active: bool | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """List all sections, optionally filtered by semester."""
    query = select(Section).options(selectinload(Section.semester))

    if semester_id:
        query = query.where(Section.semester_id == semester_id)
    if is_active is not None:
        query = query.where(Section.is_active == is_active)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(Section.name)
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    sections = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        items=sections,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1,
    )


@router.post("", response_model=SectionResponse, status_code=status.HTTP_201_CREATED)
async def create_section(
    section_data: SectionCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Create a new section."""
    result = await db.execute(select(Semester).where(Semester.id == section_data.semester_id))
    semester = result.scalar_one_or_none()
    if not semester:
        raise HTTPException(status_code=404, detail="Semester not found")

    result = await db.execute(
        select(Section).where(Section.semester_id == section_data.semester_id, Section.name == section_data.name)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Section name already exists for this semester")

    section = Section(**section_data.model_dump())
    db.add(section)
    await db.commit()
    await db.refresh(section)
    return section


@router.get("/{section_id}", response_model=SectionResponse)
async def get_section(
    section_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """Get section by ID."""
    result = await db.execute(
        select(Section).options(selectinload(Section.semester)).where(Section.id == section_id)
    )
    section = result.scalar_one_or_none()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")
    return section


@router.patch("/{section_id}", response_model=SectionResponse)
async def update_section(
    section_id: UUID,
    section_data: SectionUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Update section."""
    result = await db.execute(select(Section).where(Section.id == section_id))
    section = result.scalar_one_or_none()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")

    update_data = section_data.model_dump(exclude_unset=True)

    if "name" in update_data:
        result = await db.execute(
            select(Section).where(
                Section.semester_id == section.semester_id,
                Section.name == update_data["name"],
                Section.id != section_id,
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Section name already exists for this semester")

    for field, value in update_data.items():
        setattr(section, field, value)

    await db.commit()
    await db.refresh(section)
    return section


@router.delete("/{section_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_section(
    section_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Delete section (soft delete)."""
    result = await db.execute(select(Section).where(Section.id == section_id))
    section = result.scalar_one_or_none()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")

    section.is_active = False
    await db.commit()