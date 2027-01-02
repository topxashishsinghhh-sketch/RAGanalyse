"""Staff assignment endpoints."""
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.dependencies import require_admin, get_db, get_current_active_user
from app.models.staff_assignment import StaffAssignment
from app.models.user import User, Role
from app.schemas.staff_assignment import (
    StaffAssignmentCreate,
    StaffAssignmentUpdate,
    StaffAssignmentResponse,
)
from app.schemas.common import PaginatedResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse[StaffAssignmentResponse])
async def list_staff_assignments(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    staff_id: UUID | None = None,
    academic_group_id: UUID | None = None,
    is_active: bool | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """List staff assignments (admin only)."""
    query = select(StaffAssignment).options(
        selectinload(StaffAssignment.staff),
        selectinload(StaffAssignment.academic_group),
        selectinload(StaffAssignment.assigned_by_user),
    )

    if staff_id:
        query = query.where(StaffAssignment.staff_id == staff_id)
    if academic_group_id:
        query = query.where(StaffAssignment.academic_group_id == academic_group_id)
    if is_active is not None:
        query = query.where(StaffAssignment.is_active == is_active)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(StaffAssignment.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    assignments = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        items=assignments,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1,
    )


@router.post("", response_model=StaffAssignmentResponse, status_code=status.HTTP_201_CREATED)
async def create_staff_assignment(
    assignment_data: StaffAssignmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Assign staff to academic group (admin only)."""
    # Verify staff exists and is teacher
    result = await db.execute(select(User).where(User.id == assignment_data.staff_id))
    staff = result.scalar_one_or_none()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff user not found")
    if staff.role != Role.TEACHER:
        raise HTTPException(status_code=400, detail="User must have teacher role")

    # Verify academic group exists
    from app.models.college_structure import AcademicGroup
    result = await db.execute(select(AcademicGroup).where(AcademicGroup.id == assignment_data.academic_group_id))
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Academic group not found")

    # Check if assignment already exists
    result = await db.execute(
        select(StaffAssignment).where(
            StaffAssignment.staff_id == assignment_data.staff_id,
            StaffAssignment.academic_group_id == assignment_data.academic_group_id,
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Assignment already exists")

    assignment = StaffAssignment(
        staff_id=assignment_data.staff_id,
        academic_group_id=assignment_data.academic_group_id,
        assigned_by=current_user.id,
        can_publish=assignment_data.can_publish,
    )
    db.add(assignment)
    await db.commit()
    return await _load(db, assignment.id)


async def _load(db: AsyncSession, assignment_id: UUID) -> StaffAssignment:
    """Reload with relationships, so the response can be built."""
    result = await db.execute(
        select(StaffAssignment)
        .options(
            selectinload(StaffAssignment.staff),
            selectinload(StaffAssignment.academic_group),
            selectinload(StaffAssignment.assigned_by_user),
        )
        .where(StaffAssignment.id == assignment_id)
        .execution_options(populate_existing=True)
    )
    return result.scalar_one()


@router.get("/my", response_model=List[StaffAssignmentResponse])
async def get_my_assignments(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get current staff member's assignments."""
    if current_user.role != Role.TEACHER:
        raise HTTPException(status_code=403, detail="Only teachers have assignments")

    result = await db.execute(
        select(StaffAssignment)
        .options(
            selectinload(StaffAssignment.academic_group),
            selectinload(StaffAssignment.assigned_by_user),
        )
        .where(StaffAssignment.staff_id == current_user.id, StaffAssignment.is_active == True)
    )
    return result.scalars().all()


@router.get("/{assignment_id}", response_model=StaffAssignmentResponse)
async def get_staff_assignment(
    assignment_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Get staff assignment by ID."""
    result = await db.execute(
        select(StaffAssignment)
        .options(
            selectinload(StaffAssignment.staff),
            selectinload(StaffAssignment.academic_group),
            selectinload(StaffAssignment.assigned_by_user),
        )
        .where(StaffAssignment.id == assignment_id)
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return assignment


@router.patch("/{assignment_id}", response_model=StaffAssignmentResponse)
async def update_staff_assignment(
    assignment_id: UUID,
    assignment_data: StaffAssignmentUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Update staff assignment."""
    result = await db.execute(select(StaffAssignment).where(StaffAssignment.id == assignment_id))
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    update_data = assignment_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(assignment, field, value)

    await db.commit()
    return await _load(db, assignment.id)


@router.delete("/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_staff_assignment(
    assignment_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Delete staff assignment."""
    result = await db.execute(select(StaffAssignment).where(StaffAssignment.id == assignment_id))
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")

    await db.delete(assignment)
    await db.commit()