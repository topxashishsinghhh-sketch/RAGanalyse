"""Notice models with types, statuses, audience, and validity."""
import enum
from datetime import datetime
from typing import Optional, List
from uuid import uuid4

from sqlalchemy import (
    String,
    Text,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    UniqueConstraint,
    Boolean,
    Integer,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class NoticeType(str, enum.Enum):
    """Type of notice."""
    POLICY = "policy"
    RULE = "rule"
    CIRCULAR = "circular"
    EXAM = "exam"
    EVENT = "event"
    UPDATE = "update"


class NoticeStatus(str, enum.Enum):
    """Status of notice based on validity dates."""
    SCHEDULED = "scheduled"    # Posted but valid_from is in future
    ACTIVE = "active"          # Currently valid (valid_from <= now <= valid_until)
    EXPIRED = "expired"        # valid_until has passed
    REPLACED = "replaced"      # Superseded by another notice
    CANCELLED = "cancelled"    # Explicitly cancelled


class Notice(Base):
    """Main notice/document model."""
    __tablename__ = "notices"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    title: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )
    type: Mapped[NoticeType] = mapped_column(
        Enum(NoticeType, native_enum=False),
        nullable=False,
        index=True,
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    summary: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    source_file_path: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )
    source_file_name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    page_count: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )

    # Audience
    is_for_all_students: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
    )

    # Validity dates (Asia/Kolkata timezone)
    posted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
    valid_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    valid_until: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )
    action_deadline: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )
    is_until_replaced: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    # Status (computed from dates, but stored for querying)
    status: Mapped[NoticeStatus] = mapped_column(
        Enum(NoticeStatus, native_enum=False),
        default=NoticeStatus.SCHEDULED,
        nullable=False,
        index=True,
    )

    # Replacement/cancellation tracking
    replaces_notice_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("notices.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    replaced_by_notice_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("notices.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    cancellation_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Metadata
    created_by: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    updated_by: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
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
    published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )

    # Relationships
    created_by_user: Mapped["User"] = relationship(
        "User",
        back_populates="created_notices",
        foreign_keys=[created_by],
    )
    updated_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        back_populates="updated_notices",
        foreign_keys=[updated_by],
    )
    audiences: Mapped[List["NoticeAudience"]] = relationship(
        "NoticeAudience",
        back_populates="notice",
        cascade="all, delete-orphan",
        order_by="NoticeAudience.academic_group_id",
    )
    history: Mapped[List["NoticeHistory"]] = relationship(
        "NoticeHistory",
        back_populates="notice",
        cascade="all, delete-orphan",
        order_by="NoticeHistory.created_at.desc()",
    )
    replaces: Mapped[Optional["Notice"]] = relationship(
        "Notice",
        remote_side=[id],
        foreign_keys=[replaces_notice_id],
    )
    replaced_by: Mapped[Optional["Notice"]] = relationship(
        "Notice",
        remote_side=[id],
        foreign_keys=[replaced_by_notice_id],
    )
    embeddings: Mapped[List["NoticeEmbedding"]] = relationship(
        "NoticeEmbedding",
        back_populates="notice",
        cascade="all, delete-orphan",
    )
    bookmarks: Mapped[List["Bookmark"]] = relationship(
        "Bookmark",
        back_populates="notice",
        cascade="all, delete-orphan",
    )
    tags: Mapped[List["NoticeTag"]] = relationship(
        "NoticeTag",
        back_populates="notice",
        cascade="all, delete-orphan",
    )
    # Delivery tracking
    deliveries: Mapped[List["NoticeDelivery"]] = relationship(
        "NoticeDelivery",
        back_populates="notice",
        cascade="all, delete-orphan",
    )
    # Forwarding
    forwards: Mapped[List["NoticeForward"]] = relationship(
        "NoticeForward",
        back_populates="notice",
        cascade="all, delete-orphan",
    )
    # Approval workflow
    approval: Mapped[Optional["NoticeApproval"]] = relationship(
        "NoticeApproval",
        back_populates="notice",
        cascade="all, delete-orphan",
        uselist=False,
    )
    # Review requests
    review_requests: Mapped[List["ReviewRequest"]] = relationship(
        "ReviewRequest",
        back_populates="notice",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_notice_type_status", "type", "status"),
        Index("ix_notice_validity_range", "valid_from", "valid_until"),
        Index("ix_notice_action_deadline", "action_deadline"),
        Index("ix_notice_posted_type", "posted_at", "type"),
    )

    def __repr__(self) -> str:
        return f"<Notice(id={self.id}, title={self.title[:50]}, type={self.type}, status={self.status})>"


class NoticeAudience(Base):
    """Link between notice and academic groups for targeted audience."""
    __tablename__ = "notice_audiences"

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
    academic_group_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_groups.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    notice: Mapped["Notice"] = relationship(
        "Notice",
        back_populates="audiences",
    )
    academic_group: Mapped["AcademicGroup"] = relationship(
        "AcademicGroup",
        back_populates="notice_audiences",
    )

    __table_args__ = (
        UniqueConstraint("notice_id", "academic_group_id", name="uq_notice_audience_unique"),
        Index("ix_notice_audience_notice_group", "notice_id", "academic_group_id"),
    )

    def __repr__(self) -> str:
        return f"<NoticeAudience(notice_id={self.notice_id}, group_id={self.academic_group_id})>"


class NoticeHistory(Base):
    """Audit trail for notice changes."""
    __tablename__ = "notice_history"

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
    changed_by: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    field_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    old_value: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    new_value: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    change_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )  # created, updated, published, extended, replaced, cancelled
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    # Relationships
    notice: Mapped["Notice"] = relationship(
        "Notice",
        back_populates="history",
    )
    changed_by_user: Mapped["User"] = relationship("User")

    __table_args__ = (
        Index("ix_notice_history_notice_created", "notice_id", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<NoticeHistory(notice_id={self.notice_id}, field={self.field_name}, type={self.change_type})>"