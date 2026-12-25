"""Staff assignment model for teacher/staff publishing permissions."""
from datetime import datetime
from typing import Optional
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


class StaffAssignment(Base):
    """Staff/teacher assignment to academic groups for publishing."""
    __tablename__ = "staff_assignments"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    staff_id: Mapped[UUID] = mapped_column(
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
    assigned_by: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    can_publish: Mapped[bool] = mapped_column(
        default=True,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        default=True,
        nullable=False,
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
    staff: Mapped["User"] = relationship(
        "User",
        back_populates="staff_assignments",
        foreign_keys=[staff_id],
    )
    academic_group: Mapped["AcademicGroup"] = relationship(
        "AcademicGroup",
        back_populates="staff_assignments",
    )
    assigned_by_user: Mapped["User"] = relationship(
        "User",
        foreign_keys=[assigned_by],
    )

    __table_args__ = (
        UniqueConstraint("staff_id", "academic_group_id", name="uq_staff_assignment_unique"),
        Index("ix_staff_assignment_staff_active", "staff_id", "is_active"),
        Index("ix_staff_assignment_group_active", "academic_group_id", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<StaffAssignment(staff_id={self.staff_id}, group_id={self.academic_group_id})>"