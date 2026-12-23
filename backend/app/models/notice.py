"""Notice and notice-version models."""
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Notice(Base):
    """A notice, policy, rule, circular, exam update or news item."""
    __tablename__ = "notices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)  # policy / rule / circular / exam / update / news
    content: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=True)

    # Who can see it
    audience: Mapped[str] = mapped_column(String(50), nullable=False)  # students / parents / teachers / all
    target_level: Mapped[str] = mapped_column(String(50), nullable=True)
    target_id: Mapped[int] = mapped_column(Integer, nullable=True, index=True)

    # Timing (India time)
    posted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    status: Mapped[str] = mapped_column(
        String(30), default="active", nullable=False, index=True
    )  # draft / scheduled / active / expired / archived / replaced / cancelled
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    # Why the notice exists now: new / update / extension / cancellation / temporary_exception
    change_kind: Mapped[str] = mapped_column(String(50), default="new", nullable=False)
    # Optional stored PDF filename (in UPLOAD_DIR). Content holds the text (typed or extracted).
    pdf_file: Mapped[str] = mapped_column(String(255), nullable=True)

    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    versions: Mapped[list["NoticeVersion"]] = relationship(
        back_populates="notice", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Notice(id={self.id}, title={self.title})>"


class NoticeVersion(Base):
    """Kept history of a notice when it is updated."""
    __tablename__ = "notice_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    notice_id: Mapped[int] = mapped_column(
        ForeignKey("notices.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    notice: Mapped["Notice"] = relationship(back_populates="versions")

    def __repr__(self) -> str:
        return f"<NoticeVersion(id={self.id}, notice_id={self.notice_id}, version={self.version_number})>"
