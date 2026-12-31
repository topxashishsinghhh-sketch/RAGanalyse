"""Semester endpoints."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.dependencies import require_admin, get_db, get_current_active_user
from app.models.college_structure import Semester, AdmissionYear
from app.models.user import User
from app.schemas.college_structure import (
    SemesterCreate,
    SemesterUpdate,
    SemesterResponse,
)
from app.schemas.common import PaginatedResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse[SemesterResponse])
async def list_semesters(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    admission_year_id: UUID | None = None,
    is_active: bool | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """List all semesters, optionally filtered by admission year."""
    query = select(Semester).options(selectinload(Semester.admission_year))

    if admission_year_id:
        query = query.where(Semester.admission_year_id == admission_year_id)
    if is_active is not None:
        query = query.where(Semester.is_active == is_active)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(Semester.number)
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    semesters = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        items=semesters,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1,
    )


@router.post("", response_model=SemesterResponse, status_code=status.HTTP_201_CREATED)
async def create_semester(
    semester_data: SemesterCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Create a new semester."""
    result = await db.execute(select(AdmissionYear).where(AdmissionYear.id == semester_data.admission_year_id))
    ay = result.scalar_one_or_none()
    if not ay:
        raise HTTPException(status_code=404, detail="Admission year not found")

    result = await db.execute(
        select(Semester).where(Semester.admission_year_id == semester_data.admission_year_id, Semester.number == semester_data.number)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Semester number already exists for this admission year")

    semester = Semester(**semester_data.model_dump())
    db.add(semester)
    await db.commit()
    await db.refresh(semester)
    return semester


@router.get("/{semester_id}", response_model=SemesterResponse)
async def get_semester(
    semester_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """Get semester by ID."""
    result = await db.execute(
        select(Semester).options(selectinload(Semester.admission_year)).where(Semester.id == semester_id)
    )
    semester = result.scalar_one_or_none()
    if not semester:
        raise HTTPException(status_code=404, detail="Semester not found")
    return semester


@router.patch("/{semester_id}", response_model=SemesterResponse)
async def update_semester(
    semester_id: UUID,
    semester_data: SemesterUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Update semester."""
    result = await db.execute(select(Semester).where(Semester.id == semester_id))
    semester = result.scalar_one_or_none()
    if not semester:
        raise HTTPException(status_code=404, detail="Semester not found")

    update_data = semester_data.model_dump(exclude_unset=True)

    if "number" in update_data:
        result = await db.execute(
            select(Semester).where(
                Semester.admission_year_id == semester.admission_year_id,
                Semester.number == update_data["number"],
                Semester.id != semester_id,
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Semester number already exists for this admission year")

    for field, value in update_data.items():
        setattr(semester, field, value)

    await db.commit()
    await db.refresh(semester)
    return semester


@router.delete("/{semester_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_semester(
    semester_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Delete semester (soft delete)."""
    result = await db.execute(select(Semester).where(Semester.id == semester_id))
    semester = result.scalar_one_or_none()
    if not semester:
        raise HTTPException(status_code=404, detail="Semester not found")

    semester.is_active = False
    await db.commit()