"""Academic group endpoints - composite groups for audience targeting."""
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.dependencies import require_admin, get_db, get_current_active_user, require_staff
from app.models.college_structure import (
    AcademicGroup,
    Program,
    Branch,
    SubBranch,
    AdmissionYear,
    Semester,
    Section,
)
from app.models.user import User
from app.schemas.college_structure import (
    AcademicGroupCreate,
    AcademicGroupUpdate,
    AcademicGroupResponse,
    AcademicGroupTreeResponse,
)
from app.schemas.common import PaginatedResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse[AcademicGroupResponse])
async def list_academic_groups(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    program_id: UUID | None = None,
    branch_id: UUID | None = None,
    sub_branch_id: UUID | None = None,
    admission_year_id: UUID | None = None,
    semester_id: UUID | None = None,
    section_id: UUID | None = None,
    is_active: bool | None = None,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """List all academic groups with filters."""
    query = select(AcademicGroup).options(
        selectinload(AcademicGroup.program),
        selectinload(AcademicGroup.branch),
        selectinload(AcademicGroup.sub_branch),
        selectinload(AcademicGroup.admission_year),
        selectinload(AcademicGroup.semester),
        selectinload(AcademicGroup.section),
    )

    if program_id:
        query = query.where(AcademicGroup.program_id == program_id)
    if branch_id:
        query = query.where(AcademicGroup.branch_id == branch_id)
    if sub_branch_id:
        query = query.where(AcademicGroup.sub_branch_id == sub_branch_id)
    if admission_year_id:
        query = query.where(AcademicGroup.admission_year_id == admission_year_id)
    if semester_id:
        query = query.where(AcademicGroup.semester_id == semester_id)
    if section_id:
        query = query.where(AcademicGroup.section_id == section_id)
    if is_active is not None:
        query = query.where(AcademicGroup.is_active == is_active)
    if search:
        query = query.where(AcademicGroup.name.ilike(f"%{search}%"))

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(AcademicGroup.name)
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    groups = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        items=groups,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1,
    )


@router.get("/tree", response_model=List[AcademicGroupTreeResponse])
async def get_academic_group_tree(
    program_id: UUID | None = None,
    branch_id: UUID | None = None,
    sub_branch_id: UUID | None = None,
    admission_year_id: UUID | None = None,
    semester_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """Get hierarchical tree of academic groups for audience selection."""
    # Build base query
    query = select(AcademicGroup).options(
        selectinload(AcademicGroup.program),
        selectinload(AcademicGroup.branch),
        selectinload(AcademicGroup.sub_branch),
        selectinload(AcademicGroup.admission_year),
        selectinload(AcademicGroup.semester),
        selectinload(AcademicGroup.section),
    ).where(AcademicGroup.is_active == True)

    if program_id:
        query = query.where(AcademicGroup.program_id == program_id)
    if branch_id:
        query = query.where(AcademicGroup.branch_id == branch_id)
    if sub_branch_id:
        query = query.where(AcademicGroup.sub_branch_id == sub_branch_id)
    if admission_year_id:
        query = query.where(AcademicGroup.admission_year_id == admission_year_id)
    if semester_id:
        query = query.where(AcademicGroup.semester_id == semester_id)

    result = await db.execute(query)
    groups = result.scalars().all()

    # Build tree response
    tree_items = []
    for group in groups:
        tree_items.append(AcademicGroupTreeResponse(
            program_id=group.program_id,
            program_code=group.program.code,
            program_name=group.program.name,
            program_has_branches=group.program.has_branches,
            program_has_sub_branches=group.program.has_sub_branches,
            branch_id=group.branch_id,
            branch_code=group.branch.code if group.branch else None,
            branch_name=group.branch.name if group.branch else None,
            branch_has_sub_branches=group.branch.has_sub_branches if group.branch else None,
            sub_branch_id=group.sub_branch_id,
            sub_branch_code=group.sub_branch.code if group.sub_branch else None,
            sub_branch_name=group.sub_branch.name if group.sub_branch else None,
            admission_year_id=group.admission_year_id,
            admission_year=group.admission_year.year,
            semester_id=group.semester_id,
            semester_number=group.semester.number,
            semester_name=group.semester.name,
            section_id=group.section_id,
            section_name=group.section.name if group.section else None,
            academic_group_id=group.id,
            academic_group_name=group.name,
        ))

    return tree_items


@router.post("", response_model=AcademicGroupResponse, status_code=status.HTTP_201_CREATED)
async def create_academic_group(
    group_data: AcademicGroupCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Create a new academic group."""
    # Verify all referenced entities exist and are consistent
    result = await db.execute(select(Program).where(Program.id == group_data.program_id))
    program = result.scalar_one_or_none()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")

    if group_data.branch_id:
        result = await db.execute(
            select(Branch).where(Branch.id == group_data.branch_id, Branch.program_id == group_data.program_id)
        )
        branch = result.scalar_one_or_none()
        if not branch:
            raise HTTPException(status_code=400, detail="Branch does not belong to this program")

    if group_data.sub_branch_id:
        if not group_data.branch_id:
            raise HTTPException(status_code=400, detail="Branch required when sub-branch is specified")
        result = await db.execute(
            select(SubBranch).where(
                SubBranch.id == group_data.sub_branch_id,
                SubBranch.branch_id == group_data.branch_id
            )
        )
        sub_branch = result.scalar_one_or_none()
        if not sub_branch:
            raise HTTPException(status_code=400, detail="Sub-branch does not belong to this branch")

    result = await db.execute(select(AdmissionYear).where(AdmissionYear.id == group_data.admission_year_id))
    ay = result.scalar_one_or_none()
    if not ay:
        raise HTTPException(status_code=404, detail="Admission year not found")

    # Verify admission year matches program/branch/sub-branch
    if ay.program_id != group_data.program_id:
        raise HTTPException(status_code=400, detail="Admission year program mismatch")
    if ay.branch_id != group_data.branch_id:
        raise HTTPException(status_code=400, detail="Admission year branch mismatch")
    if ay.sub_branch_id != group_data.sub_branch_id:
        raise HTTPException(status_code=400, detail="Admission year sub-branch mismatch")

    result = await db.execute(
        select(Semester).where(Semester.id == group_data.semester_id, Semester.admission_year_id == group_data.admission_year_id)
    )
    semester = result.scalar_one_or_none()
    if not semester:
        raise HTTPException(status_code=400, detail="Semester does not belong to this admission year")

    if group_data.section_id:
        result = await db.execute(
            select(Section).where(Section.id == group_data.section_id, Section.semester_id == group_data.semester_id)
        )
        section = result.scalar_one_or_none()
        if not section:
            raise HTTPException(status_code=400, detail="Section does not belong to this semester")

    # Check uniqueness
    result = await db.execute(
        select(AcademicGroup).where(
            AcademicGroup.program_id == group_data.program_id,
            AcademicGroup.branch_id == group_data.branch_id,
            AcademicGroup.sub_branch_id == group_data.sub_branch_id,
            AcademicGroup.admission_year_id == group_data.admission_year_id,
            AcademicGroup.semester_id == group_data.semester_id,
            AcademicGroup.section_id == group_data.section_id,
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Academic group already exists for this combination")

    group = AcademicGroup(**group_data.model_dump())
    db.add(group)
    await db.commit()
    await db.refresh(group)
    return group


@router.get("/{group_id}", response_model=AcademicGroupResponse)
async def get_academic_group(
    group_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """Get academic group by ID."""
    result = await db.execute(
        select(AcademicGroup).options(
            selectinload(AcademicGroup.program),
            selectinload(AcademicGroup.branch),
            selectinload(AcademicGroup.sub_branch),
            selectinload(AcademicGroup.admission_year),
            selectinload(AcademicGroup.semester),
            selectinload(AcademicGroup.section),
        ).where(AcademicGroup.id == group_id)
    )
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Academic group not found")
    return group


@router.patch("/{group_id}", response_model=AcademicGroupResponse)
async def update_academic_group(
    group_id: UUID,
    group_data: AcademicGroupUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Update academic group."""
    result = await db.execute(select(AcademicGroup).where(AcademicGroup.id == group_id))
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Academic group not found")

    update_data = group_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(group, field, value)

    await db.commit()
    await db.refresh(group)
    return group


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_academic_group(
    group_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Delete academic group (soft delete)."""
    result = await db.execute(select(AcademicGroup).where(AcademicGroup.id == group_id))
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Academic group not found")

    group.is_active = False
    await db.commit()