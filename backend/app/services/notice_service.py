"""Notice service - core business logic for notice management."""
import os
from app.core.config import settings
from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from fastapi import UploadFile

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import selectinload

from app.models.notice import Notice, NoticeType, NoticeStatus, NoticeAudience, NoticeHistory
from app.models.college_structure import AcademicGroup
from app.models.user import User, Role
from app.schemas.common import PaginatedResponse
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
    NoticeForwardRequest,
)
from app.services.embedding_service import EmbeddingService
from app.services.pdf_service import PDFService
from app.core.exceptions import NotFoundError, PermissionError, BusinessLogicError, ValidationError


class NoticeService:
    """Service for notice operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def _check_staff_permission(
        self,
        current_user: User,
        academic_group_ids: List[UUID],
        is_for_all: bool,
    ) -> None:
        """Check if staff has permission to publish to target groups."""
        if current_user.role == Role.ADMIN:
            return

        if is_for_all and current_user.role != Role.ADMIN:
            raise PermissionError("Only admins can publish to all students")

        if not academic_group_ids:
            return

        # Check staff assignments
        from app.models.staff_assignment import StaffAssignment
        result = await self.db.execute(
            select(StaffAssignment.academic_group_id).where(
                StaffAssignment.staff_id == current_user.id,
                StaffAssignment.is_active == True,
                StaffAssignment.can_publish == True,
                StaffAssignment.academic_group_id.in_(academic_group_ids),
            )
        )
        allowed_groups = {row[0] for row in result.all()}
        requested_groups = set(academic_group_ids)

        if not requested_groups.issubset(allowed_groups):
            unauthorized = requested_groups - allowed_groups
            raise PermissionError(f"Not authorized to publish to groups: {unauthorized}")

    async def _compute_status(
        self,
        valid_from: datetime,
        valid_until: Optional[datetime],
        is_until_replaced: bool,
        cancelled_at: Optional[datetime] = None,
        posted_at: Optional[datetime] = None,
    ) -> NoticeStatus:
        """Compute notice status based on dates."""
        if cancelled_at:
            return NoticeStatus.CANCELLED

        now = datetime.now(timezone.utc)

        if posted_at and now < posted_at:
            return NoticeStatus.SCHEDULED

        if now < valid_from:
            return NoticeStatus.SCHEDULED

        if is_until_replaced:
            return NoticeStatus.ACTIVE

        if valid_until and now > valid_until:
            return NoticeStatus.EXPIRED

        return NoticeStatus.ACTIVE

    async def list_notices(
        self,
        page: int = 1,
        page_size: int = 20,
        type: Optional[NoticeType] = None,
        status: Optional[NoticeStatus] = None,
        is_for_all_students: Optional[bool] = None,
        academic_group_id: Optional[UUID] = None,
        created_by: Optional[UUID] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        search: Optional[str] = None,
        current_user: User = None,
    ):
        """List notices with access control."""
        query = select(Notice).options(
            selectinload(Notice.audiences).selectinload(NoticeAudience.academic_group)
        )

        # Role-based filtering
        if current_user.role == Role.STUDENT:
            # Students only see published notices for their approved group
            from app.models.student_profile import StudentProfile, ProfileStatus
            result = await self.db.execute(
                select(StudentProfile.academic_group_id).where(
                    StudentProfile.user_id == current_user.id,
                    StudentProfile.status == ProfileStatus.APPROVED,
                )
            )
            student_group = result.scalar_one_or_none()
            if not student_group:
                # No approved profile - return empty
                return PaginatedResponse(
                    items=[],
                    total=0,
                    page=page,
                    page_size=page_size,
                    total_pages=0,
                    has_next=False,
                    has_prev=False,
                )

            # Filter: published notices that target this student's group or all students
            query = query.where(
                Notice.published_at.isnot(None),
                or_(
                    Notice.is_for_all_students == True,
                    Notice.id.in_(
                        select(NoticeAudience.notice_id).where(
                            NoticeAudience.academic_group_id == student_group
                        )
                    ),
                ),
            )

        elif current_user.role == Role.TEACHER:
            # Staff see notices they created or for their assigned groups
            from app.models.staff_assignment import StaffAssignment
            result = await self.db.execute(
                select(StaffAssignment.academic_group_id).where(
                    StaffAssignment.staff_id == current_user.id,
                    StaffAssignment.is_active == True,
                )
            )
            assigned_groups = {row[0] for row in result.all()}

            query = query.where(
                or_(
                    Notice.created_by == current_user.id,
                    Notice.is_for_all_students == True,
                    Notice.id.in_(
                        select(NoticeAudience.notice_id).where(
                            NoticeAudience.academic_group_id.in_(assigned_groups)
                        )
                    ) if assigned_groups else False,
                )
            )

        # Apply filters
        if type:
            query = query.where(Notice.type == type)
        if status:
            query = query.where(Notice.status == status)
        if is_for_all_students is not None:
            query = query.where(Notice.is_for_all_students == is_for_all_students)
        if academic_group_id:
            query = query.where(
                Notice.id.in_(
                    select(NoticeAudience.notice_id).where(
                        NoticeAudience.academic_group_id == academic_group_id
                    )
                )
            )
        if created_by:
            query = query.where(Notice.created_by == created_by)
        if date_from:
            query = query.where(Notice.posted_at >= date_from)
        if date_to:
            query = query.where(Notice.posted_at <= date_to)
        if search:
            query = query.where(
                or_(
                    Notice.title.ilike(f"%{search}%"),
                    Notice.content.ilike(f"%{search}%"),
                    Notice.summary.ilike(f"%{search}%"),
                )
            )

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query)

        # Pagination
        query = query.order_by(Notice.posted_at.desc().nullslast(), Notice.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.db.execute(query)
        notices = result.scalars().all()

        total_pages = (total + page_size - 1) // page_size

        items = [NoticeListResponse.model_validate(n) for n in notices]

        return PaginatedResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_prev=page > 1,
        )

    async def create_notice(self, notice_data: NoticeCreate, current_user: User) -> NoticeResponse:
        """Create a new draft notice."""
        await self._check_staff_permission(current_user, notice_data.academic_group_ids, notice_data.is_for_all_students)

        # Compute initial status
        now = datetime.now(timezone.utc)
        status = await self._compute_status(
            valid_from=notice_data.valid_from,
            valid_until=notice_data.valid_until,
            is_until_replaced=notice_data.is_until_replaced,
            posted_at=now,
        )

        notice = Notice(
            title=notice_data.title,
            type=notice_data.type,
            content=notice_data.content,
            summary=notice_data.summary,
            is_for_all_students=notice_data.is_for_all_students,
            valid_from=notice_data.valid_from,
            valid_until=notice_data.valid_until,
            action_deadline=notice_data.action_deadline,
            is_until_replaced=notice_data.is_until_replaced,
            status=status,
            replaces_notice_id=notice_data.replaces_notice_id,
            created_by=current_user.id,
        )

        self.db.add(notice)
        await self.db.flush()

        # Add audiences
        if not notice_data.is_for_all_students:
            for group_id in notice_data.academic_group_ids:
                audience = NoticeAudience(notice_id=notice.id, academic_group_id=group_id)
                self.db.add(audience)

        # Add history
        history = NoticeHistory(
            notice_id=notice.id,
            changed_by=current_user.id,
            field_name="created",
            new_value=notice.title,
            change_type="created",
            description=f"Created notice: {notice.title}",
        )
        self.db.add(history)

        await self.db.commit()

        # Eager-load relationships for serialization
        result = await self.db.execute(
            select(Notice)
            .options(
                selectinload(Notice.audiences).selectinload(NoticeAudience.academic_group),
                selectinload(Notice.created_by_user),
            )
            .where(Notice.id == notice.id)
        )
        notice = result.scalar_one()

        return NoticeResponse.model_validate(notice)

    async def upload_notice(
        self,
        file: UploadFile,
        current_user: User,
        embedding_service: EmbeddingService,
        title: str = "",
        notice_type: NoticeType = NoticeType.CIRCULAR,
        is_for_all_students: bool = False,
        academic_group_ids: Optional[List[UUID]] = None,
        valid_until: Optional[datetime] = None,
        is_until_replaced: bool = False,
    ) -> NoticeResponse:
        """Upload and process a PDF notice."""
        pdf_service = PDFService()
        academic_group_ids = [] if is_for_all_students else (academic_group_ids or [])
        await self._check_staff_permission(current_user, academic_group_ids, is_for_all_students)
        data = await file.read()
        await file.seek(0)
        if not data.startswith(b"%PDF") or len(data) > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
            raise ValidationError(f"Upload a PDF of at most {settings.MAX_FILE_SIZE_MB} MB")
        content, metadata = await pdf_service.extract_text(file)
        if not content.strip():
            raise ValidationError("This PDF has no selectable text. Scanned images are not supported yet.")
        filename = os.path.basename((file.filename or "notice.pdf").replace("\\", "/"))

        # Create draft notice with extracted content
        notice_data = NoticeCreate(
            title=(title.strip() or metadata.get("title") or filename)[:255],
            type=notice_type,
            content=content,
            summary=metadata.get("summary"),
            is_for_all_students=is_for_all_students,
            valid_from=datetime.now(timezone.utc),
            valid_until=None if is_until_replaced else valid_until,
            is_until_replaced=is_until_replaced,
            academic_group_ids=academic_group_ids,
        )

        # Save file
        upload_dir = settings.UPLOAD_DIR
        os.makedirs(upload_dir, exist_ok=True)
        file_path = os.path.join(upload_dir, f"{current_user.id}_{datetime.now().timestamp()}_{filename}")
        with open(file_path, "wb") as f:
            f.write(await file.read())

        notice = Notice(
            title=notice_data.title,
            type=notice_data.type,
            content=notice_data.content,
            summary=notice_data.summary,
            is_for_all_students=notice_data.is_for_all_students,
            valid_from=notice_data.valid_from,
            valid_until=notice_data.valid_until,
            action_deadline=notice_data.action_deadline,
            is_until_replaced=notice_data.is_until_replaced,
            source_file_path=file_path,
            source_file_name=filename,
            page_count=metadata.get("page_count"),
            status=NoticeStatus.SCHEDULED,
            created_by=current_user.id,
        )

        self.db.add(notice)
        await self.db.flush()
        for group_id in academic_group_ids:
            self.db.add(NoticeAudience(notice_id=notice.id, academic_group_id=group_id))
        await self.db.commit()

        # Eager-load relationships for serialization
        result = await self.db.execute(
            select(Notice)
            .options(
                selectinload(Notice.audiences).selectinload(NoticeAudience.academic_group),
                selectinload(Notice.created_by_user),
            )
            .where(Notice.id == notice.id)
        )
        notice = result.scalar_one()

        return NoticeResponse.model_validate(notice)

    async def get_notice(self, notice_id: UUID, current_user: User) -> NoticeResponse:
        """Get notice by ID with access control."""
        result = await self.db.execute(
            select(Notice)
            .options(
                selectinload(Notice.audiences).selectinload(NoticeAudience.academic_group),
                selectinload(Notice.created_by_user),
            )
            .where(Notice.id == notice_id)
        )
        notice = result.scalar_one_or_none()
        if not notice:
            raise NotFoundError("Notice not found")

        # Check access
        if not await self._can_access_notice(notice, current_user):
            raise PermissionError("Not authorized to view this notice")

        return NoticeResponse.model_validate(notice)

    async def _can_access_notice(self, notice: Notice, current_user: User) -> bool:
        """Check if user can access notice."""
        if current_user.role == Role.ADMIN:
            return True

        if notice.created_by == current_user.id:
            return True

        if current_user.role == Role.STUDENT:
            # Must be published and target student's group
            if not notice.published_at:
                return False
            from app.models.student_profile import StudentProfile, ProfileStatus
            result = await self.db.execute(
                select(StudentProfile.academic_group_id).where(
                    StudentProfile.user_id == current_user.id,
                    StudentProfile.status == ProfileStatus.APPROVED,
                )
            )
            student_group = result.scalar_one_or_none()
            if not student_group:
                return False

            if notice.is_for_all_students:
                return True

            result = await self.db.execute(
                select(NoticeAudience).where(
                    NoticeAudience.notice_id == notice.id,
                    NoticeAudience.academic_group_id == student_group,
                )
            )
            return result.scalar_one_or_none() is not None

        if current_user.role == Role.TEACHER:
            from app.models.staff_assignment import StaffAssignment
            result = await self.db.execute(
                select(StaffAssignment.academic_group_id).where(
                    StaffAssignment.staff_id == current_user.id,
                    StaffAssignment.is_active == True,
                )
            )
            assigned_groups = {row[0] for row in result.all()}

            if notice.is_for_all_students:
                return True

            result = await self.db.execute(
                select(NoticeAudience).where(
                    NoticeAudience.notice_id == notice.id,
                    NoticeAudience.academic_group_id.in_(assigned_groups),
                )
            )
            return result.scalar_one_or_none() is not None

        return False

    async def update_notice(
        self,
        notice_id: UUID,
        notice_data: NoticeUpdate,
        current_user: User,
    ) -> NoticeResponse:
        """Update a draft notice."""
        result = await self.db.execute(
            select(Notice).where(Notice.id == notice_id)
        )
        notice = result.scalar_one_or_none()
        if not notice:
            raise NotFoundError("Notice not found")

        # Only creator or admin can update
        if notice.created_by != current_user.id and current_user.role != Role.ADMIN:
            raise PermissionError("Not authorized to update this notice")

        # Cannot update published notices
        if notice.published_at:
            raise BusinessLogicError("Cannot update published notice. Use extend, replace, or cancel.")

        update_data = notice_data.model_dump(exclude_unset=True)
        academic_group_ids = update_data.pop("academic_group_ids", None)
        is_for_all = update_data.get("is_for_all_students", notice.is_for_all_students)

        if academic_group_ids is not None:
            await self._check_staff_permission(current_user, academic_group_ids, is_for_all)
            # Update audiences
            await self.db.execute(
                select(NoticeAudience).where(NoticeAudience.notice_id == notice_id)
            )
            # Delete old audiences
            from sqlalchemy import delete
            await self.db.execute(delete(NoticeAudience).where(NoticeAudience.notice_id == notice_id))
            for group_id in academic_group_ids:
                self.db.add(NoticeAudience(notice_id=notice_id, academic_group_id=group_id))

        # Track changes for history
        for field, value in update_data.items():
            old_value = getattr(notice, field)
            if old_value != value:
                history = NoticeHistory(
                    notice_id=notice.id,
                    changed_by=current_user.id,
                    field_name=field,
                    old_value=str(old_value) if old_value is not None else None,
                    new_value=str(value) if value is not None else None,
                    change_type="updated",
                    description=f"Updated {field}",
                )
                self.db.add(history)
                setattr(notice, field, value)

        # Recompute status if dates changed
        if any(f in update_data for f in ["valid_from", "valid_until", "is_until_replaced"]):
            notice.status = await self._compute_status(
                valid_from=notice.valid_from,
                valid_until=notice.valid_until,
                is_until_replaced=notice.is_until_replaced,
                cancelled_at=notice.cancelled_at,
                posted_at=notice.posted_at,
            )

        await self.db.commit()
        await self.db.refresh(notice)
        return NoticeResponse.model_validate(notice)

    async def publish_notice(
        self,
        notice_id: UUID,
        publish_request: NoticePublishRequest,
        current_user: User,
        embedding_service: EmbeddingService,
    ) -> NoticeResponse:
        """Publish a notice after confirmation."""
        result = await self.db.execute(
            select(Notice).where(Notice.id == notice_id)
        )
        notice = result.scalar_one_or_none()
        if not notice:
            raise NotFoundError("Notice not found")

        if notice.published_at:
            raise BusinessLogicError("Notice already published")

        if notice.created_by != current_user.id and current_user.role != Role.ADMIN:
            raise PermissionError("Not authorized to publish this notice")

        # Verify confirmed values match notice
        if notice.type != publish_request.confirmed_type:
            raise ValidationError(f"Type mismatch: notice has {notice.type}, confirmed {publish_request.confirmed_type}")

        # Check audiences
        confirmed_audience = set(publish_request.confirmed_audience)
        current_audience = set()
        if not notice.is_for_all_students:
            result = await self.db.execute(
                select(NoticeAudience.academic_group_id).where(NoticeAudience.notice_id == notice_id)
            )
            current_audience = {row[0] for row in result.all()}

            # Reject publishing group notice with no audience
            if not current_audience:
                raise ValidationError("Group notice must have at least one audience group to publish")

        if confirmed_audience != current_audience:
            raise ValidationError("Audience mismatch")

        # Verify dates
        if notice.valid_from != publish_request.confirmed_valid_from:
            raise ValidationError("valid_from mismatch")
        if notice.valid_until != publish_request.confirmed_valid_until:
            raise ValidationError("valid_until mismatch")
        if notice.action_deadline != publish_request.confirmed_action_deadline:
            raise ValidationError("action_deadline mismatch")
        if notice.is_until_replaced != publish_request.confirmed_is_until_replaced:
            raise ValidationError("is_until_replaced mismatch")

        # Permission check for audiences
        await self._check_staff_permission(current_user, list(confirmed_audience), notice.is_for_all_students)

        # Publish
        now = datetime.now(timezone.utc)
        notice.published_at = now
        notice.status = await self._compute_status(
            valid_from=notice.valid_from,
            valid_until=notice.valid_until,
            is_until_replaced=notice.is_until_replaced,
            posted_at=now,
        )
        notice.updated_by = current_user.id

        # If this notice replaces another, mark the original as REPLACED
        if notice.replaces_notice_id:
            result = await self.db.execute(
                select(Notice).where(Notice.id == notice.replaces_notice_id)
            )
            original = result.scalar_one_or_none()
            if original:
                original.status = NoticeStatus.REPLACED
                original.updated_by = current_user.id
                history = NoticeHistory(
                    notice_id=original.id,
                    changed_by=current_user.id,
                    field_name="replaced",
                    new_value=now.isoformat(),
                    change_type="replaced",
                    description=f"Replaced by notice {notice.id} on publish",
                )
                self.db.add(history)

        history = NoticeHistory(
            notice_id=notice.id,
            changed_by=current_user.id,
            field_name="published",
            new_value=now.isoformat(),
            change_type="published",
            description="Notice published",
        )
        self.db.add(history)

        await self.db.commit()

        # Eager-load relationships for serialization
        result = await self.db.execute(
            select(Notice)
            .options(
                selectinload(Notice.audiences).selectinload(NoticeAudience.academic_group),
                selectinload(Notice.created_by_user),
            )
            .where(Notice.id == notice.id)
        )
        notice = result.scalar_one()

        # Generate embeddings asynchronously
        await embedding_service.generate_embeddings(notice.id)
        await self.sync_deliveries(notice.id)

        return NoticeResponse.model_validate(notice)

    async def sync_deliveries(self, notice_id: UUID) -> None:
        """Add a delivery row for every current recipient who has none (includes late joiners)."""
        from app.models.student_profile import StudentProfile, ProfileStatus
        from app.models.staff_assignment import StaffAssignment
        from app.models.notice_delivery import NoticeDelivery, DeliveryStatus

        notice = (await self.db.execute(select(Notice).where(Notice.id == notice_id))).scalar_one_or_none()
        if not notice or not notice.published_at or notice.status in (NoticeStatus.CANCELLED, NoticeStatus.REPLACED):
            return

        students = select(StudentProfile.user_id, StudentProfile.academic_group_id).where(
            StudentProfile.status == ProfileStatus.APPROVED
        )
        teachers = select(StaffAssignment.staff_id, StaffAssignment.academic_group_id).where(
            StaffAssignment.is_active == True
        )
        if not notice.is_for_all_students:
            groups = select(NoticeAudience.academic_group_id).where(NoticeAudience.notice_id == notice_id)
            students = students.where(StudentProfile.academic_group_id.in_(groups))
            teachers = teachers.where(StaffAssignment.academic_group_id.in_(groups))

        have = set((await self.db.execute(
            select(NoticeDelivery.user_id).where(NoticeDelivery.notice_id == notice_id)
        )).scalars().all())
        for query in (students, teachers):
            for user_id, group_id in (await self.db.execute(query)).all():
                if user_id in have:
                    continue  # one row per person, even with several groups
                have.add(user_id)
                self.db.add(NoticeDelivery(
                    notice_id=notice_id, user_id=user_id,
                    academic_group_id=group_id, status=DeliveryStatus.DELIVERED,
                ))
        await self.db.commit()

    async def extend_notice(
        self,
        notice_id: UUID,
        extend_request: NoticeExtendRequest,
        current_user: User,
    ) -> NoticeResponse:
        """Extend a notice's validity."""
        result = await self.db.execute(
            select(Notice).where(Notice.id == notice_id)
        )
        notice = result.scalar_one_or_none()
        if not notice:
            raise NotFoundError("Notice not found")

        if notice.created_by != current_user.id and current_user.role != Role.ADMIN:
            raise PermissionError("Not authorized to extend this notice")

        if not notice.published_at:
            raise BusinessLogicError("Cannot extend unpublished notice")

        if notice.status == NoticeStatus.CANCELLED:
            raise BusinessLogicError("Cannot extend cancelled notice")

        if notice.is_until_replaced:
            raise BusinessLogicError("Cannot extend notice that is valid until replaced")

        if extend_request.new_valid_until <= notice.valid_until:
            raise ValidationError("New valid_until must be after current valid_until")

        old_valid_until = notice.valid_until
        notice.valid_until = extend_request.new_valid_until
        notice.status = await self._compute_status(
            valid_from=notice.valid_from,
            valid_until=notice.valid_until,
            is_until_replaced=notice.is_until_replaced,
            cancelled_at=notice.cancelled_at,
            posted_at=notice.posted_at,
        )
        notice.updated_by = current_user.id

        history = NoticeHistory(
            notice_id=notice.id,
            changed_by=current_user.id,
            field_name="valid_until",
            old_value=old_valid_until.isoformat() if old_valid_until else None,
            new_value=extend_request.new_valid_until.isoformat(),
            change_type="extended",
            description=extend_request.reason,
        )
        self.db.add(history)

        await self.db.commit()
        await self.db.refresh(notice)
        return NoticeResponse.model_validate(notice)

    async def replace_notice(
        self,
        replace_request: NoticeReplaceRequest,
        current_user: User,
        embedding_service: EmbeddingService,
    ) -> NoticeResponse:
        """Replace a notice with a new version."""
        # Get original notice
        result = await self.db.execute(
            select(Notice).where(Notice.id == replace_request.original_notice_id)
        )
        original = result.scalar_one_or_none()
        if not original:
            raise NotFoundError("Original notice not found")

        if original.created_by != current_user.id and current_user.role != Role.ADMIN:
            raise PermissionError("Not authorized to replace this notice")

        if original.status == NoticeStatus.CANCELLED:
            raise BusinessLogicError("Cannot replace cancelled notice")

        # Create new notice
        new_notice_data = replace_request.new_notice
        await self._check_staff_permission(current_user, new_notice_data.academic_group_ids, new_notice_data.is_for_all_students)

        now = datetime.now(timezone.utc)
        new_notice = Notice(
            title=new_notice_data.title,
            type=new_notice_data.type,
            content=new_notice_data.content,
            summary=new_notice_data.summary,
            is_for_all_students=new_notice_data.is_for_all_students,
            valid_from=new_notice_data.valid_from,
            valid_until=new_notice_data.valid_until,
            action_deadline=new_notice_data.action_deadline,
            is_until_replaced=new_notice_data.is_until_replaced,
            replaces_notice_id=original.id,
            status=await self._compute_status(
                valid_from=new_notice_data.valid_from,
                valid_until=new_notice_data.valid_until,
                is_until_replaced=new_notice_data.is_until_replaced,
                posted_at=now,
            ),
            created_by=current_user.id,
        )

        self.db.add(new_notice)
        await self.db.flush()

        # Add audiences for new notice
        if not new_notice_data.is_for_all_students:
            for group_id in new_notice_data.academic_group_ids:
                self.db.add(NoticeAudience(notice_id=new_notice.id, academic_group_id=group_id))

        # Update original notice - link to replacement but keep original active until new one is published
        original.replaced_by_notice_id = new_notice.id
        original.updated_by = current_user.id

        history = NoticeHistory(
            notice_id=original.id,
            changed_by=current_user.id,
            field_name="replaced",
            new_value=str(new_notice.id),
            change_type="replaced",
            description=replace_request.replacement_reason,
        )
        self.db.add(history)

        await self.db.commit()

        # Eager-load audiences and academic_group for serialization
        result = await self.db.execute(
            select(Notice)
            .options(
                selectinload(Notice.audiences).selectinload(NoticeAudience.academic_group),
                selectinload(Notice.created_by_user),
            )
            .where(Notice.id == new_notice.id)
        )
        new_notice = result.scalar_one()

        # Generate embeddings for the new draft notice
        await embedding_service.generate_embeddings(new_notice.id)

        return NoticeResponse.model_validate(new_notice)

    async def cancel_notice(
        self,
        notice_id: UUID,
        cancel_request: NoticeCancelRequest,
        current_user: User,
    ) -> NoticeResponse:
        """Cancel a notice."""
        result = await self.db.execute(
            select(Notice).where(Notice.id == notice_id)
        )
        notice = result.scalar_one_or_none()
        if not notice:
            raise NotFoundError("Notice not found")

        if notice.created_by != current_user.id and current_user.role != Role.ADMIN:
            raise PermissionError("Not authorized to cancel this notice")

        if notice.status == NoticeStatus.CANCELLED:
            raise BusinessLogicError("Notice already cancelled")

        now = datetime.now(timezone.utc)
        notice.cancelled_at = now
        notice.cancellation_reason = cancel_request.reason
        notice.status = NoticeStatus.CANCELLED
        notice.updated_by = current_user.id

        history = NoticeHistory(
            notice_id=notice.id,
            changed_by=current_user.id,
            field_name="cancelled",
            new_value=now.isoformat(),
            change_type="cancelled",
            description=cancel_request.reason,
        )
        self.db.add(history)

        await self.db.commit()

        # Eager-load relationships for serialization
        result = await self.db.execute(
            select(Notice)
            .options(
                selectinload(Notice.audiences).selectinload(NoticeAudience.academic_group),
                selectinload(Notice.created_by_user),
            )
            .where(Notice.id == notice.id)
        )
        notice = result.scalar_one()

        return NoticeResponse.model_validate(notice)

    async def get_history(self, notice_id: UUID, current_user: User) -> List[NoticeHistoryResponse]:
        """Get notice change history."""
        notice = await self.get_notice(notice_id, current_user)  # Checks access
        result = await self.db.execute(
            select(NoticeHistory)
            .where(NoticeHistory.notice_id == notice_id)
            .order_by(NoticeHistory.created_at.desc())
        )
        history = result.scalars().all()
        return [NoticeHistoryResponse.model_validate(h) for h in history]

    async def get_audiences(self, notice_id: UUID, current_user: User) -> List[NoticeAudienceResponse]:
        """Get notice audiences."""
        await self.get_notice(notice_id, current_user)  # Checks access
        result = await self.db.execute(
            select(NoticeAudience)
            .options(selectinload(NoticeAudience.academic_group))
            .where(NoticeAudience.notice_id == notice_id)
        )
        audiences = result.scalars().all()
        return [NoticeAudienceResponse.model_validate(a) for a in audiences]

    async def delete_notice(self, notice_id: UUID) -> None:
        """Delete a notice (admin only)."""
        result = await self.db.execute(select(Notice).where(Notice.id == notice_id))
        notice = result.scalar_one_or_none()
        if not notice:
            raise NotFoundError("Notice not found")

        await self.db.delete(notice)
        await self.db.commit()

    async def track_notice_open(self, notice_id: UUID, current_user: User) -> None:
        """Record first and last opened time. Only people allowed to read the notice."""
        from app.models.notice_delivery import NoticeDelivery, DeliveryStatus

        await self.get_notice(notice_id, current_user)  # raises if not allowed
        await self.sync_deliveries(notice_id)
        delivery = (await self.db.execute(
            select(NoticeDelivery).where(
                NoticeDelivery.notice_id == notice_id, NoticeDelivery.user_id == current_user.id
            )
        )).scalar_one_or_none()
        if not delivery:
            return  # not a recipient (for example an admin)

        now = datetime.now(timezone.utc)
        delivery.first_opened_at = delivery.first_opened_at or now
        delivery.last_opened_at = now
        if delivery.status == DeliveryStatus.DELIVERED:
            delivery.status = DeliveryStatus.OPENED
        await self.db.commit()

    async def acknowledge_notice(self, notice_id: UUID, current_user: User) -> None:
        """Acknowledge a notice (for students with tasks)."""
        from app.models.notice_delivery import NoticeDelivery, DeliveryStatus

        await self.track_notice_open(notice_id, current_user)
        result = await self.db.execute(
            select(NoticeDelivery).where(
                NoticeDelivery.notice_id == notice_id,
                NoticeDelivery.user_id == current_user.id,
            )
        )
        delivery = result.scalar_one_or_none()

        if not delivery:
            raise NotFoundError("Delivery record not found")

        if delivery.status == DeliveryStatus.DONE:
            return  # Already acknowledged

        delivery.status = DeliveryStatus.ACKNOWLEDGED
        delivery.acknowledged_at = datetime.now(timezone.utc)
        await self.db.commit()

    async def forward_notice(
        self,
        notice_id: UUID,
        forward_data: "NoticeForwardRequest",
        current_user: User,
    ) -> NoticeResponse:
        """Forward a notice to additional groups (teacher only)."""
        from app.models.notice_delivery import NoticeDelivery, DeliveryStatus, NoticeForward
        from app.models.student_profile import StudentProfile, ProfileStatus

        # Only teachers can forward
        if current_user.role != Role.TEACHER:
            raise PermissionError("Only teachers can forward notices")

        # Get the original notice
        result = await self.db.execute(
            select(Notice)
            .options(
                selectinload(Notice.audiences).selectinload(NoticeAudience.academic_group),
            )
            .where(Notice.id == notice_id)
        )
        original_notice = result.scalar_one_or_none()
        if not original_notice:
            raise NotFoundError("Original notice not found")

        # Check if user is authorized to forward this notice
        if original_notice.created_by != current_user.id and current_user.role != Role.ADMIN:
            raise PermissionError("Not authorized to forward this notice")

        if original_notice.status == NoticeStatus.CANCELLED:
            raise BusinessLogicError("Cannot forward cancelled notice")

        # Validate target groups
        target_group_ids = forward_data.academic_group_ids
        from app.models.staff_assignment import StaffAssignment
        result = await self.db.execute(
            select(StaffAssignment.academic_group_id).where(
                StaffAssignment.staff_id == current_user.id,
                StaffAssignment.is_active == True,
                StaffAssignment.can_publish == True,
                StaffAssignment.academic_group_id.in_(target_group_ids),
            )
        )
        allowed_groups = {row[0] for row in result.all()}
        requested_groups = set(target_group_ids)

        if not requested_groups.issubset(allowed_groups):
            unauthorized = requested_groups - allowed_groups
            raise PermissionError(f"Not authorized to forward to groups: {unauthorized}")

        # Create new notice as forwarded copy
        now = datetime.now(timezone.utc)
        new_notice = Notice(
            title=original_notice.title,
            type=original_notice.type,
            content=original_notice.content,
            summary=original_notice.summary,
            is_for_all_students=False,
            valid_from=now,
            valid_until=None,
            action_deadline=forward_data.task_due_date,
            is_until_replaced=False,
            status=NoticeStatus.SCHEDULED,
            replaces_notice_id=original_notice.id,
            created_by=current_user.id,
        )

        self.db.add(new_notice)
        await self.db.flush()

        # Add audiences for target groups
        for group_id in target_group_ids:
            self.db.add(NoticeAudience(notice_id=new_notice.id, academic_group_id=group_id))

        # Record the forward action
        forward_record = NoticeForward(
            notice_id=original_notice.id,
            forwarded_by=current_user.id,
            academic_group_ids=target_group_ids,
            forward_note=forward_data.note,
            task_due_date=forward_data.task_due_date,
        )
        self.db.add(forward_record)

        # Create delivery records for students in target groups
        from app.models.student_profile import StudentProfile, ProfileStatus
        result = await self.db.execute(
            select(StudentProfile.user_id, StudentProfile.academic_group_id).where(
                StudentProfile.status == ProfileStatus.APPROVED,
                StudentProfile.academic_group_id.in_(target_group_ids),
            )
        )
        student_recipients = result.all()

        for user_id, academic_group_id in student_recipients:
            delivery = NoticeDelivery(
                notice_id=new_notice.id,
                user_id=user_id,
                academic_group_id=academic_group_id,
                status=DeliveryStatus.DELIVERED,
                forwarded_by=current_user.id,
                forwarded_from_delivery_id=None,
                forward_note=forward_data.note,
                task_due_date=forward_data.task_due_date,
            )
            self.db.add(delivery)

        # Also create deliveries for teachers in those groups (for reference)
        result = await self.db.execute(
            select(StaffAssignment.staff_id, StaffAssignment.academic_group_id).where(
                StaffAssignment.is_active == True,
                StaffAssignment.academic_group_id.in_(target_group_ids),
            )
        )
        teacher_assignments = result.all()
        for staff_id, academic_group_id in teacher_assignments:
            delivery = NoticeDelivery(
                notice_id=new_notice.id,
                user_id=staff_id,
                academic_group_id=academic_group_id,
                status=DeliveryStatus.DELIVERED,
                forwarded_by=current_user.id,
                forwarded_from_delivery_id=None,
                forward_note=forward_data.note,
                task_due_date=forward_data.task_due_date,
            )
            self.db.add(delivery)

        await self.db.commit()

        # Eager-load for serialization
        result = await self.db.execute(
            select(Notice)
            .options(
                selectinload(Notice.audiences).selectinload(NoticeAudience.academic_group),
                selectinload(Notice.created_by_user),
            )
            .where(Notice.id == new_notice.id)
        )
        new_notice = result.scalar_one()

        return NoticeResponse.model_validate(new_notice)

    async def get_delivery_report(
        self,
        notice_id: UUID,
        current_user: User,
        status: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        """Get delivery report for a notice (admin/teacher view)."""
        from app.models.notice_delivery import NoticeDelivery, DeliveryStatus
        from app.models.student_profile import StudentProfile

        if current_user.role == Role.STUDENT:
            raise PermissionError("Not authorized")
        notice = await self.get_notice(notice_id, current_user)  # Checks access
        await self.sync_deliveries(notice_id)

        # Build query
        query = select(NoticeDelivery).options(
            selectinload(NoticeDelivery.user),
            selectinload(NoticeDelivery.academic_group),
        ).where(NoticeDelivery.notice_id == notice_id)

        # Role-based filtering
        if current_user.role == Role.TEACHER:
            from app.models.staff_assignment import StaffAssignment
            result = await self.db.execute(
                select(StaffAssignment.academic_group_id).where(
                    StaffAssignment.staff_id == current_user.id,
                    StaffAssignment.is_active == True,
                )
            )
            assigned_groups = {row[0] for row in result.all()}
            query = query.where(NoticeDelivery.academic_group_id.in_(assigned_groups))
        elif current_user.role == Role.STUDENT:
            # Students shouldn't access this endpoint
            raise PermissionError("Not authorized")

        # Apply filters
        if status:
            query = query.where(NoticeDelivery.status == DeliveryStatus(status))
        if date_from:
            query = query.where(NoticeDelivery.first_opened_at >= datetime.fromisoformat(f"{date_from[:10]}T00:00:00+05:30"))
        if date_to:
            query = query.where(NoticeDelivery.first_opened_at <= datetime.fromisoformat(f"{date_to[:10]}T23:59:59+05:30"))

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query)

        # Pagination
        query = query.order_by(NoticeDelivery.updated_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.db.execute(query)
        deliveries = result.scalars().all()

        # Build response
        items = []
        for d in deliveries:
            items.append({
                "id": str(d.id),
                "user": {
                    "id": str(d.user.id),
                    "full_name": d.user.full_name,
                    "email": d.user.email,
                },
                "academic_group": d.academic_group.name if d.academic_group else None,
                "status": d.status.value,
                "first_opened_at": d.first_opened_at.isoformat() if d.first_opened_at else None,
                "last_opened_at": d.last_opened_at.isoformat() if d.last_opened_at else None,
                "acknowledged_at": d.acknowledged_at.isoformat() if d.acknowledged_at else None,
                "done_at": d.done_at.isoformat() if d.done_at else None,
                "forward_note": d.forward_note,
                "task_due_date": d.task_due_date.isoformat() if d.task_due_date else None,
            })

        # Calculate totals
        total_query = select(func.count(NoticeDelivery.id)).where(NoticeDelivery.notice_id == notice_id)
        if current_user.role == Role.TEACHER:
            from app.models.staff_assignment import StaffAssignment
            result = await self.db.execute(
                select(StaffAssignment.academic_group_id).where(
                    StaffAssignment.staff_id == current_user.id,
                    StaffAssignment.is_active == True,
                )
            )
            assigned_groups = {row[0] for row in result.all()}
            total_query = total_query.where(NoticeDelivery.academic_group_id.in_(assigned_groups))

        total = await self.db.scalar(total_query)

        stats = {
            "total": total,
            "delivered": 0,
            "opened": 0,
            "acknowledged": 0,
            "done": 0,
        }
        # Get stats
        stat_query = select(NoticeDelivery.status, func.count(NoticeDelivery.id)).where(
            NoticeDelivery.notice_id == notice_id
        ).group_by(NoticeDelivery.status)
        if current_user.role == Role.TEACHER:
            stat_query = stat_query.where(NoticeDelivery.academic_group_id.in_(assigned_groups))
        stat_result = await self.db.execute(stat_query)
        for status_val, count in stat_result.all():
            if status_val.value == "delivered":
                stats["delivered"] = count
            elif status_val.value == "opened":
                stats["opened"] = count
            elif status_val.value == "acknowledged":
                stats["acknowledged"] = count
            elif status_val.value == "done":
                stats["done"] = count

        total_pages = (total + page_size - 1) // page_size

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1,
            "stats": stats,
        }

    async def get_my_deliveries(
        self,
        current_user: User,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        """Get current user's notice deliveries (student/teacher view)."""
        from app.models.notice_delivery import NoticeDelivery, DeliveryStatus
        from app.models.notice import Notice, NoticeType, NoticeStatus

        query = select(NoticeDelivery).options(
            selectinload(NoticeDelivery.notice).selectinload(Notice.audiences),
        ).where(NoticeDelivery.user_id == current_user.id)

        if status:
            query = query.where(NoticeDelivery.status == DeliveryStatus(status))

        query = query.order_by(NoticeDelivery.updated_at.desc())

        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query)

        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.db.execute(query)
        deliveries = result.scalars().all()

        items = []
        for d in deliveries:
            items.append({
                "id": str(d.id),
                "notice": {
                    "id": str(d.notice.id),
                    "title": d.notice.title,
                    "type": d.notice.type.value,
                    "status": d.notice.status.value,
                    "valid_from": d.notice.valid_from.isoformat(),
                    "valid_until": d.notice.valid_until.isoformat() if d.notice.valid_until else None,
                    "action_deadline": d.notice.action_deadline.isoformat() if d.notice.action_deadline else None,
                },
                "status": d.status.value,
                "first_opened_at": d.first_opened_at.isoformat() if d.first_opened_at else None,
                "last_opened_at": d.last_opened_at.isoformat() if d.last_opened_at else None,
                "acknowledged_at": d.acknowledged_at.isoformat() if d.acknowledged_at else None,
                "done_at": d.done_at.isoformat() if d.done_at else None,
                "forward_note": d.forward_note,
                "task_due_date": d.task_due_date.isoformat() if d.task_due_date else None,
            })

        total_pages = (total + page_size - 1) // page_size

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1,
        }