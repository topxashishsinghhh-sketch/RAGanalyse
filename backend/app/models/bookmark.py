"""Bookmark model for student personal bookmarks."""
from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Bookmark(Base):
    """Student bookmark for a notice."""
    __tablename__ = "bookmarks"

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
    notice_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("notices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    note: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="bookmarks",
    )
    notice: Mapped["Notice"] = relationship(
        "Notice",
        back_populates="bookmarks",
    )

    __table_args__ = (
        UniqueConstraint("user_id", "notice_id", name="uq_bookmark_user_notice"),
        Index("ix_bookmark_user_created", "user_id", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Bookmark(user_id={self.user_id}, notice_id={self.notice_id})>"