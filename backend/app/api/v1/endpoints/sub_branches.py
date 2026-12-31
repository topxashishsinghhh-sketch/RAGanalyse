"""Sub-branch endpoints."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.dependencies import require_admin, get_db, get_current_active_user
from app.models.college_structure import SubBranch, Branch
from app.models.user import User
from app.schemas.college_structure import (
    SubBranchCreate,
    SubBranchUpdate,
    SubBranchResponse,
)
from app.schemas.common import PaginatedResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse[SubBranchResponse])
async def list_sub_branches(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    branch_id: UUID | None = None,
    is_active: bool | None = None,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """List all sub-branches, optionally filtered by branch."""
    query = select(SubBranch).options(selectinload(SubBranch.branch))

    if branch_id:
        query = query.where(SubBranch.branch_id == branch_id)
    if is_active is not None:
        query = query.where(SubBranch.is_active == is_active)
    if search:
        query = query.where(
            (SubBranch.code.ilike(f"%{search}%")) |
            (SubBranch.name.ilike(f"%{search}%"))
        )

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(SubBranch.display_order, SubBranch.code)
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    sub_branches = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        items=sub_branches,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1,
    )


@router.post("", response_model=SubBranchResponse, status_code=status.HTTP_201_CREATED)
async def create_sub_branch(
    sub_branch_data: SubBranchCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Create a new sub-branch."""
    result = await db.execute(
        select(Branch).options(selectinload(Branch.program)).where(Branch.id == sub_branch_data.branch_id)
    )
    branch = result.scalar_one_or_none()
    if not branch:
        raise HTTPException(status_code=404, detail="Branch not found")

    if not branch.has_sub_branches:
        raise HTTPException(status_code=400, detail="Branch does not support sub-branches")

    result = await db.execute(
        select(SubBranch).where(SubBranch.branch_id == sub_branch_data.branch_id, SubBranch.code == sub_branch_data.code)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Sub-branch code already exists in this branch")

    sub_branch = SubBranch(**sub_branch_data.model_dump())
    db.add(sub_branch)
    await db.commit()
    await db.refresh(sub_branch)
    return sub_branch


@router.get("/{sub_branch_id}", response_model=SubBranchResponse)
async def get_sub_branch(
    sub_branch_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """Get sub-branch by ID."""
    result = await db.execute(
        select(SubBranch).options(selectinload(SubBranch.branch)).where(SubBranch.id == sub_branch_id)
    )
    sub_branch = result.scalar_one_or_none()
    if not sub_branch:
        raise HTTPException(status_code=404, detail="Sub-branch not found")
    return sub_branch


@router.patch("/{sub_branch_id}", response_model=SubBranchResponse)
async def update_sub_branch(
    sub_branch_id: UUID,
    sub_branch_data: SubBranchUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Update sub-branch."""
    result = await db.execute(select(SubBranch).where(SubBranch.id == sub_branch_id))
    sub_branch = result.scalar_one_or_none()
    if not sub_branch:
        raise HTTPException(status_code=404, detail="Sub-branch not found")

    update_data = sub_branch_data.model_dump(exclude_unset=True)

    if "code" in update_data:
        result = await db.execute(
            select(SubBranch).where(
                SubBranch.branch_id == sub_branch.branch_id,
                SubBranch.code == update_data["code"],
                SubBranch.id != sub_branch_id
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Sub-branch code already exists in this branch")

    for field, value in update_data.items():
        setattr(sub_branch, field, value)

    await db.commit()
    await db.refresh(sub_branch)
    return sub_branch


@router.delete("/{sub_branch_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_sub_branch(
    sub_branch_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Delete sub-branch (soft delete)."""
    result = await db.execute(select(SubBranch).where(SubBranch.id == sub_branch_id))
    sub_branch = result.scalar_one_or_none()
    if not sub_branch:
        raise HTTPException(status_code=404, detail="Sub-branch not found")

    sub_branch.is_active = False
    await db.commit()