"""Admission year endpoints."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.dependencies import require_admin, get_db, get_current_active_user
from app.models.college_structure import AdmissionYear, Program, Branch, SubBranch
from app.models.user import User
from app.schemas.college_structure import (
    AdmissionYearCreate,
    AdmissionYearUpdate,
    AdmissionYearResponse,
)
from app.schemas.common import PaginatedResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse[AdmissionYearResponse])
async def list_admission_years(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    program_id: UUID | None = None,
    branch_id: UUID | None = None,
    sub_branch_id: UUID | None = None,
    is_active: bool | None = None,
    year: int | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """List all admission years with filters."""
    query = select(AdmissionYear).options(
        selectinload(AdmissionYear.program),
        selectinload(AdmissionYear.branch),
        selectinload(AdmissionYear.sub_branch),
    )

    if program_id:
        query = query.where(AdmissionYear.program_id == program_id)
    if branch_id:
        query = query.where(AdmissionYear.branch_id == branch_id)
    if sub_branch_id:
        query = query.where(AdmissionYear.sub_branch_id == sub_branch_id)
    if is_active is not None:
        query = query.where(AdmissionYear.is_active == is_active)
    if year:
        query = query.where(AdmissionYear.year == year)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(AdmissionYear.year.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    admission_years = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        items=admission_years,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1,
    )


@router.post("", response_model=AdmissionYearResponse, status_code=status.HTTP_201_CREATED)
async def create_admission_year(
    ay_data: AdmissionYearCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Create a new admission year."""
    # Verify program
    result = await db.execute(select(Program).where(Program.id == ay_data.program_id))
    program = result.scalar_one_or_none()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")

    # Verify branch if provided
    if ay_data.branch_id:
        result = await db.execute(select(Branch).where(Branch.id == ay_data.branch_id, Branch.program_id == ay_data.program_id))
        branch = result.scalar_one_or_none()
        if not branch:
            raise HTTPException(status_code=400, detail="Branch does not belong to this program")

    # Verify sub-branch if provided
    if ay_data.sub_branch_id:
        result = await db.execute(
            select(SubBranch).where(SubBranch.id == ay_data.sub_branch_id, SubBranch.branch_id == ay_data.branch_id)
        )
        sub_branch = result.scalar_one_or_none()
        if not sub_branch:
            raise HTTPException(status_code=400, detail="Sub-branch does not belong to this branch")

    # Check uniqueness
    result = await db.execute(
        select(AdmissionYear).where(
            AdmissionYear.program_id == ay_data.program_id,
            AdmissionYear.branch_id == ay_data.branch_id,
            AdmissionYear.sub_branch_id == ay_data.sub_branch_id,
            AdmissionYear.year == ay_data.year,
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Admission year already exists for this combination")

    admission_year = AdmissionYear(**ay_data.model_dump())
    db.add(admission_year)
    await db.commit()
    await db.refresh(admission_year)
    return admission_year


@router.get("/{ay_id}", response_model=AdmissionYearResponse)
async def get_admission_year(
    ay_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """Get admission year by ID."""
    result = await db.execute(
        select(AdmissionYear)
        .options(
            selectinload(AdmissionYear.program),
            selectinload(AdmissionYear.branch),
            selectinload(AdmissionYear.sub_branch),
        )
        .where(AdmissionYear.id == ay_id)
    )
    ay = result.scalar_one_or_none()
    if not ay:
        raise HTTPException(status_code=404, detail="Admission year not found")
    return ay


@router.patch("/{ay_id}", response_model=AdmissionYearResponse)
async def update_admission_year(
    ay_id: UUID,
    ay_data: AdmissionYearUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Update admission year."""
    result = await db.execute(select(AdmissionYear).where(AdmissionYear.id == ay_id))
    ay = result.scalar_one_or_none()
    if not ay:
        raise HTTPException(status_code=404, detail="Admission year not found")

    update_data = ay_data.model_dump(exclude_unset=True)

    # If year is being changed, check uniqueness
    if "year" in update_data:
        result = await db.execute(
            select(AdmissionYear).where(
                AdmissionYear.program_id == ay.program_id,
                AdmissionYear.branch_id == ay.branch_id,
                AdmissionYear.sub_branch_id == ay.sub_branch_id,
                AdmissionYear.year == update_data["year"],
                AdmissionYear.id != ay_id,
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Admission year already exists for this combination")

    for field, value in update_data.items():
        setattr(ay, field, value)

    await db.commit()
    await db.refresh(ay)
    return ay


@router.delete("/{ay_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_admission_year(
    ay_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Delete admission year (soft delete)."""
    result = await db.execute(select(AdmissionYear).where(AdmissionYear.id == ay_id))
    ay = result.scalar_one_or_none()
    if not ay:
        raise HTTPException(status_code=404, detail="Admission year not found")

    ay.is_active = False
    await db.commit()