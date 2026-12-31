"""Program endpoints."""
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.dependencies import require_admin, get_db, get_current_active_user
from app.models.college_structure import Program
from app.models.user import User
from app.schemas.college_structure import (
    ProgramCreate,
    ProgramUpdate,
    ProgramResponse,
)
from app.schemas.common import PaginatedResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse[ProgramResponse])
async def list_programs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    is_active: bool | None = None,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """List all programs."""
    query = select(Program)

    if is_active is not None:
        query = query.where(Program.is_active == is_active)
    if search:
        query = query.where(
            (Program.code.ilike(f"%{search}%")) |
            (Program.name.ilike(f"%{search}%"))
        )

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(Program.display_order, Program.code)
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    programs = result.scalars().all()

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        items=programs,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1,
    )


@router.post("", response_model=ProgramResponse, status_code=status.HTTP_201_CREATED)
async def create_program(
    program_data: ProgramCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Create a new program."""
    result = await db.execute(select(Program).where(Program.code == program_data.code))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Program code already exists")

    program = Program(**program_data.model_dump())
    db.add(program)
    await db.commit()
    await db.refresh(program)
    return program


@router.get("/{program_id}", response_model=ProgramResponse)
async def get_program(
    program_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_active_user),
):
    """Get program by ID."""
    result = await db.execute(select(Program).where(Program.id == program_id))
    program = result.scalar_one_or_none()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    return program


@router.patch("/{program_id}", response_model=ProgramResponse)
async def update_program(
    program_id: UUID,
    program_data: ProgramUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Update program."""
    result = await db.execute(select(Program).where(Program.id == program_id))
    program = result.scalar_one_or_none()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")

    update_data = program_data.model_dump(exclude_unset=True)

    # Check code uniqueness if changed
    if "code" in update_data:
        result = await db.execute(
            select(Program).where(Program.code == update_data["code"], Program.id != program_id)
        )
        if result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Program code already exists")

    for field, value in update_data.items():
        setattr(program, field, value)

    await db.commit()
    await db.refresh(program)
    return program


@router.delete("/{program_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_program(
    program_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Delete program (soft delete)."""
    result = await db.execute(select(Program).where(Program.id == program_id))
    program = result.scalar_one_or_none()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")

    program.is_active = False
    await db.commit()