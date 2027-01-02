"""Notice endpoints - core publishing and management."""
from datetime import datetime, timezone
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload

from app.core.dependencies import require_admin, require_staff, get_db, get_current_active_user
from app.models.notice import Notice, NoticeType, NoticeStatus, NoticeAudience, NoticeHistory
from app.models.college_structure import AcademicGroup
from app.models.user import User, Role
from app.schemas.notice import (
    NoticeCreate,
    NoticeUpdate,
    NoticeResponse,
    NoticeListResponse,
    NoticeAudienceResponse,
    NoticeHistoryResponse,
    NoticePublishRequest,
    NoticeExtendRequest,
    NoticeReplaceRequest,
    NoticeCancelRequest,
)
from app.schemas.common import PaginatedResponse, MessageResponse
from app.services.notice_service import NoticeService
from app.services.embedding_service import EmbeddingService
import os

from fastapi import HTTPException
from fastapi.responses import FileResponse
from app.core.dependencies import get_current_active_user

router = APIRouter()


def get_notice_service(db: AsyncSession = Depends(get_db)) -> NoticeService:
    return NoticeService(db)


def get_embedding_service(db: AsyncSession = Depends(get_db)) -> EmbeddingService:
    return EmbeddingService(db)


@router.get("", response_model=PaginatedResponse[NoticeListResponse])
async def list_notices(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    type: NoticeType | None = None,
    status: NoticeStatus | None = None,
    is_for_all_students: bool | None = None,
    academic_group_id: UUID | None = None,
    created_by: UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """List notices with filters. Staff see their assigned groups; students see published notices for them."""
    # Build query based on role
    if current_user.role == Role.ADMIN:
        # Admin sees all
        pass
    elif current_user.role == Role.TEACHER:
        # Staff sees notices they created or for their assigned groups
        pass
    else:
        # Student sees only published notices for their approved academic group
        pass

    return await notice_service.list_notices(
        page=page,
        page_size=page_size,
        type=type,
        status=status,
        is_for_all_students=is_for_all_students,
        academic_group_id=academic_group_id,
        created_by=created_by,
        date_from=date_from,
        date_to=date_to,
        search=search,
        current_user=current_user,
    )


@router.post("", response_model=NoticeResponse, status_code=status.HTTP_201_CREATED)
async def create_notice(
    notice_data: NoticeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_staff),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """Create a new notice (draft). Staff can only target their assigned groups unless admin."""
    return await notice_service.create_notice(notice_data, current_user)


@router.post("/upload", response_model=NoticeResponse, status_code=status.HTTP_201_CREATED)
async def upload_notice(
    file: UploadFile = File(...),
    title: str = Form(""),
    notice_type: NoticeType = Form(NoticeType.CIRCULAR),
    is_for_all_students: bool = Form(False),
    academic_group_ids: str = Form(""),
    valid_until: datetime | None = Form(None),
    is_until_replaced: bool = Form(False),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_staff),
    notice_service: NoticeService = Depends(get_notice_service),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
):
    """Upload a PDF notice and extract content."""
    group_ids = [UUID(x) for x in academic_group_ids.split(",") if x]
    return await notice_service.upload_notice(
        file, current_user, embedding_service,
        title=title, notice_type=notice_type,
        is_for_all_students=is_for_all_students, academic_group_ids=group_ids,
        valid_until=valid_until, is_until_replaced=is_until_replaced,
    )


@router.get("/{notice_id}", response_model=NoticeResponse)
async def get_notice(
    notice_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """Get notice by ID with access control."""
    return await notice_service.get_notice(notice_id, current_user)


@router.patch("/{notice_id}", response_model=NoticeResponse)
async def update_notice(
    notice_id: UUID,
    notice_data: NoticeUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_staff),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """Update a draft notice."""
    return await notice_service.update_notice(notice_id, notice_data, current_user)


@router.post("/{notice_id}/publish", response_model=NoticeResponse)
async def publish_notice(
    notice_id: UUID,
    publish_request: NoticePublishRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_staff),
    notice_service: NoticeService = Depends(get_notice_service),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
):
    """Publish a notice after confirmation of type, audience, and dates."""
    return await notice_service.publish_notice(notice_id, publish_request, current_user, embedding_service)


@router.post("/{notice_id}/extend", response_model=NoticeResponse)
async def extend_notice(
    notice_id: UUID,
    extend_request: NoticeExtendRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_staff),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """Extend a notice's validity period."""
    return await notice_service.extend_notice(notice_id, extend_request, current_user)


@router.post("/replace", response_model=NoticeResponse, status_code=status.HTTP_201_CREATED)
async def replace_notice(
    replace_request: NoticeReplaceRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_staff),
    notice_service: NoticeService = Depends(get_notice_service),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
):
    """Replace a notice with a new version."""
    return await notice_service.replace_notice(replace_request, current_user, embedding_service)


@router.post("/{notice_id}/cancel", response_model=NoticeResponse)
async def cancel_notice(
    notice_id: UUID,
    cancel_request: NoticeCancelRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_staff),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """Cancel a notice."""
    return await notice_service.cancel_notice(notice_id, cancel_request, current_user)


@router.get("/{notice_id}/history", response_model=List[NoticeHistoryResponse])
async def get_notice_history(
    notice_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """Get notice change history."""
    return await notice_service.get_history(notice_id, current_user)


@router.get("/{notice_id}/audiences", response_model=List[NoticeAudienceResponse])
async def get_notice_audiences(
    notice_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """Get notice audiences."""
    return await notice_service.get_audiences(notice_id, current_user)


@router.delete("/{notice_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notice(
    notice_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """Delete a notice (admin only)."""
    await notice_service.delete_notice(notice_id)

@router.get("/{notice_id}/file")
async def get_notice_file(
    notice_id: UUID,
    current_user: User = Depends(get_current_active_user),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """Return the uploaded PDF to anyone allowed to read the notice."""
    notice = await notice_service.get_notice(notice_id, current_user)
    if not notice.source_file_path or not os.path.isfile(notice.source_file_path):
        raise HTTPException(status_code=404, detail="No PDF stored for this notice")
    return FileResponse(notice.source_file_path, media_type="application/pdf")


@router.post("/{notice_id}/open", response_model=dict)
async def track_notice_open(
    notice_id: UUID,
    current_user: User = Depends(get_current_active_user),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """Track when a user opens a notice. Call this when user views the notice detail page."""
    await notice_service.track_notice_open(notice_id, current_user)
    return {"status": "ok"}


@router.post("/{notice_id}/acknowledge", response_model=dict)
async def acknowledge_notice(
    notice_id: UUID,
    current_user: User = Depends(get_current_active_user),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """Acknowledge a notice (for students with tasks)."""
    await notice_service.acknowledge_notice(notice_id, current_user)
    return {"status": "acknowledged"}


@router.post("/{notice_id}/forward", response_model=NoticeResponse, status_code=status.HTTP_201_CREATED)
async def forward_notice(
    notice_id: UUID,
    forward_data: NoticeForwardRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_staff),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """Forward a notice to additional groups (teacher only)."""
    return await notice_service.forward_notice(notice_id, forward_data, current_user)


@router.get("/{notice_id}/delivery-report", response_model=dict)
async def get_delivery_report(
    notice_id: UUID,
    status: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """Get delivery report for a notice (admin/teacher view)."""
    return await notice_service.get_delivery_report(
        notice_id, current_user, status, date_from, date_to, page, page_size
    )


@router.get("/my/deliveries", response_model=dict)
async def get_my_deliveries(
    status: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    notice_service: NoticeService = Depends(get_notice_service),
):
    """Get current user's notice deliveries (student view)."""
    return await notice_service.get_my_deliveries(current_user, status, page, page_size)
