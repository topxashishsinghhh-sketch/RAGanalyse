"""Notice delivery tracking model for per-recipient delivery status."""
import enum
from datetime import datetime
from typing import Optional
from uuid import uuid4

import sqlalchemy as sa
from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class DeliveryStatus(str, enum.Enum):
    """Delivery status for each recipient of a notice."""
    PENDING = "pending"        # Notice published but not yet delivered to recipient
    DELIVERED = "delivered"    # Notice is in recipient's inbox
    OPENED = "opened"          # Recipient has opened the notice
    ACKNOWLEDGED = "acknowledged"  # Recipient has acknowledged (if task)
    DONE = "done"              # Task completed (only for notices with tasks)


class NoticeDelivery(Base):
    """Track delivery status for each recipient of a notice."""
    __tablename__ = "notice_deliveries"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    notice_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("notices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    academic_group_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_groups.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[DeliveryStatus] = mapped_column(
        Enum(DeliveryStatus, native_enum=False),
        default=DeliveryStatus.PENDING,
        nullable=False,
        index=True,
    )
    # For tracking opens
    first_opened_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_opened_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    # For acknowledgment
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    # For task completion
    done_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    # For forwarded notices
    forwarded_by: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    forwarded_from_delivery_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("notice_deliveries.id", ondelete="SET NULL"),
        nullable=True,
    )
    # Note/task from forwarder
    forward_note: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    task_due_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    notice: Mapped["Notice"] = relationship(
        "Notice",
        back_populates="deliveries",
    )
    user: Mapped["User"] = relationship(
        "User",
        back_populates="notice_deliveries",
        foreign_keys=[user_id],
    )
    academic_group: Mapped["AcademicGroup"] = relationship(
        "AcademicGroup",
        back_populates="notice_deliveries",
    )
    forwarded_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[forwarded_by],
    )
    forwarded_from: Mapped[Optional["NoticeDelivery"]] = relationship(
        "NoticeDelivery",
        remote_side=[id],
        foreign_keys=[forwarded_from_delivery_id],
    )

    __table_args__ = (
        UniqueConstraint("notice_id", "user_id", name="uq_notice_delivery_unique"),
        Index("ix_notice_delivery_notice_status", "notice_id", "status"),
        Index("ix_notice_delivery_user_status", "user_id", "status"),
        Index("ix_notice_delivery_group_status", "academic_group_id", "status"),
    )

    def __repr__(self) -> str:
        return f"<NoticeDelivery(notice_id={self.notice_id}, user_id={self.user_id}, status={self.status})>"


class NoticeForward(Base):
    """Record of a notice being forwarded by a teacher."""
    __tablename__ = "notice_forwards"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    notice_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("notices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    forwarded_by: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Target groups for the forward - stored as PostgreSQL array
    academic_group_ids: Mapped[list[UUID]] = mapped_column(
        sa.ARRAY(UUID(as_uuid=True)),
        nullable=False,
    )
    # Optional note from forwarder
    note: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    # Task due date for forwarded recipients
    task_due_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    notice: Mapped["Notice"] = relationship("Notice")
    forwarded_by_user: Mapped["User"] = relationship(
        "User",
        foreign_keys=[forwarded_by],
    )

    def __repr__(self) -> str:
        return f"<NoticeForward(notice_id={self.notice_id}, forwarded_by={self.forwarded_by})>"


class NoticeApproval(Base):
    """Approval workflow for teacher-created notices pending admin approval."""
    __tablename__ = "notice_approvals"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    notice_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("notices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        unique=True,
    )
    teacher_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        default="pending",  # pending, approved, rejected
        nullable=False,
        index=True,
    )
    reviewed_by: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    rejection_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    notice: Mapped["Notice"] = relationship("Notice")
    teacher: Mapped["User"] = relationship(
        "User",
        foreign_keys=[teacher_id],
    )
    reviewer: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[reviewed_by],
    )

    def __repr__(self) -> str:
        return f"<NoticeApproval(notice_id={self.notice_id}, status={self.status})>"


class ReviewRequest(Base):
    """Review requests or questions on a notice from teachers/students to admin."""
    __tablename__ = "review_requests"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    notice_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("notices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    requested_by: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Optional quoted clause from the notice
    quoted_clause: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    # The question or review request
    message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        default="open",  # open, answered, closed
        nullable=False,
        index=True,
    )
    # Admin reply
    admin_reply: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    replied_by: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    replied_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    notice: Mapped["Notice"] = relationship("Notice")
    requester: Mapped["User"] = relationship(
        "User",
        foreign_keys=[requested_by],
    )
    replier: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[replied_by],
    )

    def __repr__(self) -> str:
        return f"<ReviewRequest(notice_id={self.notice_id}, status={self.status})>"