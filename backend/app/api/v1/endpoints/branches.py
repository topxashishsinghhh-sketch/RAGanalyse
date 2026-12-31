"""Branch endpoints."""
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.dependencies import require_admin, get_db, get_current_active_user
from app.models.college_structure import Branch, Program
from app.models.user import User
from app.schemas.college_structure import (
    BranchCreate,
    BranchUpdate,
    BranchResponse,
)
from app.schemas.common import PaginatedResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse[BranchResponse])
async def list_branches(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    program_id: UUID | None = None,
    is_active: bool | None = None,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """List all branches, optionally filtered by program."""
    query = select(Branch).options(selectinload(Branch.program))

    if program_id:
        query = query.where(Branch.program_id == program_id)
    if is_active is not None:
        query = query.where(Branch.is_active == is_active)
    if search:
        query = query.where(
            (Branch.code.ilike(f"%{search}%")) |
            (Branch.name.ilike(f"%{search}%"))
        )

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(Branch.display_order, Branch.code)
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    branches = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        items=branches,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1,
    )


@router.post("", response_model=BranchResponse, status_code=status.HTTP_201_CREATED)
async def create_branch(
    branch_data: BranchCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Create a new branch."""
    # Verify program exists
    result = await db.execute(select(Program).where(Program.id == branch_data.program_id))
    program = result.scalar_one_or_none()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")

    if not program.has_branches:
        raise HTTPException(status_code=400, detail="Program does not support branches")

    result = await db.execute(
        select(Branch).where(Branch.program_id == branch_data.program_id, Branch.code == branch_data.code)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Branch code already exists in this program")

    branch = Branch(**branch_data.model_dump())
    db.add(branch)
    await db.commit()
    await db.refresh(branch)
    return branch


@router.get("/{branch_id}", response_model=BranchResponse)
async def get_branch(
    branch_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """Get branch by ID."""
    result = await db.execute(
        select(Branch).options(selectinload(Branch.program)).where(Branch.id == branch_id)
    )
    branch = result.scalar_one_or_none()
    if not branch:
        raise HTTPException(status_code=404, detail="Branch not found")
    return branch


@router.patch("/{branch_id}", response_model=BranchResponse)
async def update_branch(
    branch_id: UUID,
    branch_data: BranchUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Update branch."""
    result = await db.execute(select(Branch).where(Branch.id == branch_id))
    branch = result.scalar_one_or_none()
    if not branch:
        raise HTTPException(status_code=404, detail="Branch not found")

    update_data = branch_data.model_dump(exclude_unset=True)

    if "code" in update_data:
        result = await db.execute(
            select(Branch).where(
                Branch.program_id == branch.program_id,
                Branch.code == update_data["code"],
                Branch.id != branch_id
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Branch code already exists in this program")

    for field, value in update_data.items():
        setattr(branch, field, value)

    await db.commit()
    await db.refresh(branch)
    return branch


@router.delete("/{branch_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_branch(
    branch_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Delete branch (soft delete)."""
    result = await db.execute(select(Branch).where(Branch.id == branch_id))
    branch = result.scalar_one_or_none()
    if not branch:
        raise HTTPException(status_code=404, detail="Branch not found")

    branch.is_active = False
    await db.commit()