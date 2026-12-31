"""Tag model for student personal tags."""
from datetime import datetime
from typing import List
from uuid import uuid4

from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    Index,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Tag(Base):
    """Student personal tag for notices."""
    __tablename__ = "tags"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    color: Mapped[str] = mapped_column(
        String(7),  # Hex color #RRGGBB
        default="#6B7280",
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="tags",
    )
    notice_links: Mapped[List["NoticeTag"]] = relationship(
        "NoticeTag",
        back_populates="tag",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_tag_user_name"),
        Index("ix_tag_user_created", "user_id", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Tag(id={self.id}, name={self.name}, user_id={self.user_id})>"


class NoticeTag(Base):
    """Link between notice and tag."""
    __tablename__ = "notice_tags"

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
    tag_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tags.id", ondelete="CASCADE"),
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
        back_populates="tags",
    )
    tag: Mapped["Tag"] = relationship(
        "Tag",
        back_populates="notice_links",
    )

    __table_args__ = (
        UniqueConstraint("notice_id", "tag_id", name="uq_notice_tag_unique"),
    )

    def __repr__(self) -> str:
        return f"<NoticeTag(notice_id={self.notice_id}, tag_id={self.tag_id})>"