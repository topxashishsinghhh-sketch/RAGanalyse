"""Folder model for student personal folders."""
from datetime import datetime
from typing import Optional, List
from uuid import uuid4

from sqlalchemy import (
    String,
    Text,
    DateTime,
    ForeignKey,
    Index,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Folder(Base):
    """Student personal folder for organizing notices."""
    __tablename__ = "folders"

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
        String(255),
        nullable=False,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    color: Mapped[str] = mapped_column(
        String(7),  # Hex color #RRGGBB
        default="#3B82F6",
        nullable=False,
    )
    parent_folder_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("folders.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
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
    user: Mapped["User"] = relationship(
        "User",
        back_populates="folders",
    )
    parent_folder: Mapped[Optional["Folder"]] = relationship(
        "Folder",
        back_populates="sub_folders",
        remote_side=[id],
    )
    sub_folders: Mapped[List["Folder"]] = relationship(
        "Folder",
        back_populates="parent_folder",
        cascade="all, delete-orphan",
    )
    notice_links: Mapped[List["FolderNotice"]] = relationship(
        "FolderNotice",
        back_populates="folder",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_folder_user_parent", "user_id", "parent_folder_id"),
    )

    def __repr__(self) -> str:
        return f"<Folder(id={self.id}, name={self.name}, user_id={self.user_id})>"


class FolderNotice(Base):
    """Link between folder and notice."""
    __tablename__ = "folder_notices"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    folder_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("folders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    notice_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("notices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    folder: Mapped["Folder"] = relationship(
        "Folder",
        back_populates="notice_links",
    )
    notice: Mapped["Notice"] = relationship("Notice")

    __table_args__ = (
        UniqueConstraint("folder_id", "notice_id", name="uq_folder_notice_unique"),
    )

    def __repr__(self) -> str:
        return f"<FolderNotice(folder_id={self.folder_id}, notice_id={self.notice_id})>"