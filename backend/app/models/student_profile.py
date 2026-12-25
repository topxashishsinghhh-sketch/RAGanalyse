"""Student profile model for academic group assignment."""
import enum
from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import (
    String,
    Text,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class ProfileStatus(str, enum.Enum):
    """Student profile approval status."""
    PENDING = "pending"      # Student submitted, awaiting admin approval
    APPROVED = "approved"    # Admin approved
    REJECTED = "rejected"    # Admin rejected
    CHANGE_REQUESTED = "change_requested"  # Student requested change, awaiting approval


class StudentProfile(Base):
    """Student's academic profile - links user to academic group."""
    __tablename__ = "student_profiles"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    academic_group_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_groups.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status: Mapped[ProfileStatus] = mapped_column(
        Enum(ProfileStatus, native_enum=False),
        default=ProfileStatus.PENDING,
        nullable=False,
        index=True,
    )
    roll_number: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        index=True,
    )
    registration_number: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        index=True,
    )
    approved_by: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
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
    user: Mapped["User"] = relationship(
        "User",
        back_populates="student_profile",
        foreign_keys=[user_id],
    )
    academic_group: Mapped["AcademicGroup"] = relationship(
        "AcademicGroup",
        back_populates="student_profiles",
    )
    approved_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[approved_by],
    )

    __table_args__ = (
        Index("ix_student_profile_status_group", "status", "academic_group_id"),
        Index("ix_student_profile_roll", "roll_number"),
    )

    def __repr__(self) -> str:
        return f"<StudentProfile(user_id={self.user_id}, group_id={self.academic_group_id}, status={self.status})>"