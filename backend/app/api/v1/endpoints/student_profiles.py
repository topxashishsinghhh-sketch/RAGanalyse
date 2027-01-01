"""Student profile endpoints."""
from datetime import datetime, timezone
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.dependencies import require_admin, get_db, get_current_active_user, require_staff
from app.models.student_profile import StudentProfile, ProfileStatus
from app.models.user import User, Role
from app.schemas.student_profile import (
    StudentProfileCreate,
    StudentProfileUpdate,
    StudentProfileResponse,
    StudentProfileApprovalRequest,
)
from app.schemas.common import PaginatedResponse, MessageResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse[StudentProfileResponse])
async def list_student_profiles(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: ProfileStatus | None = None,
    academic_group_id: UUID | None = None,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_staff),
):
    """List student profiles (staff/admin only)."""
    query = select(StudentProfile).options(
        selectinload(StudentProfile.user),
        selectinload(StudentProfile.academic_group),
        selectinload(StudentProfile.approved_by_user),
    )

    if status:
        query = query.where(StudentProfile.status == status)
    if academic_group_id:
        query = query.where(StudentProfile.academic_group_id == academic_group_id)
    if search:
        query = query.join(User).where(
            User.email.ilike(f"%{search}%") |
            User.full_name.ilike(f"%{search}%") |
            StudentProfile.roll_number.ilike(f"%{search}%")
        )

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(StudentProfile.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    profiles = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        items=profiles,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1,
    )


@router.post("", response_model=StudentProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_student_profile(
    profile_data: StudentProfileCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Create student profile (student creates own, pending approval)."""
    if current_user.role != Role.STUDENT:
        raise HTTPException(status_code=403, detail="Only students can create their own profile")

    # Check if profile already exists
    result = await db.execute(select(StudentProfile).where(StudentProfile.user_id == current_user.id))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Profile already exists")

    profile = StudentProfile(
        user_id=current_user.id,
        academic_group_id=profile_data.academic_group_id,
        roll_number=profile_data.roll_number,
        registration_number=profile_data.registration_number,
        status=ProfileStatus.PENDING,
    )
    db.add(profile)
    await db.commit()

    # Eager-load academic_group for serialization
    result = await db.execute(
        select(StudentProfile)
        .options(selectinload(StudentProfile.academic_group))
        .where(StudentProfile.id == profile.id)
    )
    profile = result.scalar_one()

    return profile


@router.get("/me", response_model=StudentProfileResponse)
async def get_my_profile(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get current student's profile."""
    if current_user.role != Role.STUDENT:
        raise HTTPException(status_code=403, detail="Only students have profiles")

    result = await db.execute(
        select(StudentProfile)
        .options(
            selectinload(StudentProfile.academic_group),
            selectinload(StudentProfile.approved_by_user),
        )
        .where(StudentProfile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.get("/{profile_id}", response_model=StudentProfileResponse)
async def get_student_profile(
    profile_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_staff),
):
    """Get student profile by ID (staff/admin)."""
    result = await db.execute(
        select(StudentProfile)
        .options(
            selectinload(StudentProfile.user),
            selectinload(StudentProfile.academic_group),
            selectinload(StudentProfile.approved_by_user),
        )
        .where(StudentProfile.id == profile_id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.patch("/{profile_id}", response_model=StudentProfileResponse)
async def update_student_profile(
    profile_id: UUID,
    profile_data: StudentProfileUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Update student profile."""
    result = await db.execute(select(StudentProfile).where(StudentProfile.id == profile_id))
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    # Students can only update their own pending profile
    if current_user.role == Role.STUDENT:
        if profile.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not your profile")
        if profile.status != ProfileStatus.PENDING:
            raise HTTPException(status_code=400, detail="Can only update pending profile")

    update_data = profile_data.model_dump(exclude_unset=True)

    # If academic_group_id changed, reset to pending
    if "academic_group_id" in update_data and update_data["academic_group_id"] != profile.academic_group_id:
        profile.status = ProfileStatus.PENDING
        profile.approved_by = None
        profile.approved_at = None
        profile.rejection_reason = None

    for field, value in update_data.items():
        setattr(profile, field, value)

    await db.commit()
    result = await db.execute(
        select(StudentProfile)
        .options(selectinload(StudentProfile.academic_group))
        .where(StudentProfile.id == profile.id)
        .execution_options(populate_existing=True)
    )
    return result.scalar_one()


@router.post("/{profile_id}/approve", response_model=StudentProfileResponse)
async def approve_student_profile(
    profile_id: UUID,
    approval: StudentProfileApprovalRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Approve or reject student profile (admin only)."""
    if approval.action not in ["approve", "reject"]:
        raise HTTPException(status_code=400, detail="Action must be 'approve' or 'reject'")

    result = await db.execute(select(StudentProfile).where(StudentProfile.id == profile_id))
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    if approval.action == "approve":
        profile.status = ProfileStatus.APPROVED
        profile.approved_by = current_user.id
        profile.approved_at = datetime.now(timezone.utc)
        profile.rejection_reason = None
    else:
        profile.status = ProfileStatus.REJECTED
        profile.rejection_reason = approval.rejection_reason or "No reason provided"

    await db.commit()

    # Eager-load relationships for serialization
    result = await db.execute(
        select(StudentProfile)
        .options(
            selectinload(StudentProfile.academic_group),
            selectinload(StudentProfile.approved_by_user),
        )
        .where(StudentProfile.id == profile.id)
    )
    profile = result.scalar_one()

    return profile


@router.delete("/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_student_profile(
    profile_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Delete student profile (admin only)."""
    result = await db.execute(select(StudentProfile).where(StudentProfile.id == profile_id))
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    await db.delete(profile)
    await db.commit()