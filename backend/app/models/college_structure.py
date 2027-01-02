"""College structure models: Program > Branch > SubBranch > AdmissionYear > Semester > Section."""
from datetime import datetime
from typing import Optional, List
from uuid import uuid4

from sqlalchemy import (
    String,
    Text,
    Integer,
    DateTime,
    ForeignKey,
    Index,
    UniqueConstraint,
    func,
    Boolean,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Program(Base):
    """Top-level program (e.g., BTech, MTech, MBA, BSc)."""
    __tablename__ = "programs"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    code: Mapped[str] = mapped_column(
        String(20),
        unique=True,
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
    has_branches: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    has_sub_branches: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    display_order: Mapped[int] = mapped_column(
        Integer,
        default=0,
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
    branches: Mapped[List["Branch"]] = relationship(
        "Branch",
        back_populates="program",
        cascade="all, delete-orphan",
        order_by="Branch.display_order",
    )
    admission_years: Mapped[List["AdmissionYear"]] = relationship(
        "AdmissionYear",
        back_populates="program",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Program(code={self.code}, name={self.name})>"


class Branch(Base):
    """Branch within a program (e.g., CSE, ECE, MECH)."""
    __tablename__ = "branches"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    program_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("programs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code: Mapped[str] = mapped_column(
        String(20),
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
    has_sub_branches: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    display_order: Mapped[int] = mapped_column(
        Integer,
        default=0,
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
    program: Mapped["Program"] = relationship(
        "Program",
        back_populates="branches",
    )
    sub_branches: Mapped[List["SubBranch"]] = relationship(
        "SubBranch",
        back_populates="branch",
        cascade="all, delete-orphan",
        order_by="SubBranch.display_order",
    )
    admission_years: Mapped[List["AdmissionYear"]] = relationship(
        "AdmissionYear",
        back_populates="branch",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint("program_id", "code", name="uq_branch_program_code"),
        UniqueConstraint("program_id", "name", name="uq_branch_program_name"),
        Index("ix_branch_program_active", "program_id", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<Branch(code={self.code}, name={self.name})>"


class SubBranch(Base):
    """Sub-branch within a branch (e.g., AI & ML, Data Science, Cyber Security)."""
    __tablename__ = "sub_branches"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    branch_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("branches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code: Mapped[str] = mapped_column(
        String(20),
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
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    display_order: Mapped[int] = mapped_column(
        Integer,
        default=0,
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
    branch: Mapped["Branch"] = relationship(
        "Branch",
        back_populates="sub_branches",
    )
    admission_years: Mapped[List["AdmissionYear"]] = relationship(
        "AdmissionYear",
        back_populates="sub_branch",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint("branch_id", "code", name="uq_sub_branch_branch_code"),
        UniqueConstraint("branch_id", "name", name="uq_sub_branch_branch_name"),
        Index("ix_sub_branch_branch_active", "branch_id", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<SubBranch(code={self.code}, name={self.name})>"


class AdmissionYear(Base):
    """Admission year cohort (e.g., 2023, 2024)."""
    __tablename__ = "admission_years"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    program_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("programs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    branch_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("branches.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    sub_branch_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sub_branches.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    year: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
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
    program: Mapped["Program"] = relationship(
        "Program",
        back_populates="admission_years",
    )
    branch: Mapped[Optional["Branch"]] = relationship(
        "Branch",
        back_populates="admission_years",
    )
    sub_branch: Mapped[Optional["SubBranch"]] = relationship(
        "SubBranch",
        back_populates="admission_years",
    )
    semesters: Mapped[List["Semester"]] = relationship(
        "Semester",
        back_populates="admission_year",
        cascade="all, delete-orphan",
        order_by="Semester.number",
    )

    __table_args__ = (
        UniqueConstraint(
            "program_id", "branch_id", "sub_branch_id", "year",
            name="uq_admission_year_unique"
        ),
        Index("ix_admission_year_program_branch_year", "program_id", "branch_id", "year"),
    )

    def __repr__(self) -> str:
        parts = [f"year={self.year}"]
        if self.branch_id:
            parts.append(f"branch_id={self.branch_id}")
        if self.sub_branch_id:
            parts.append(f"sub_branch_id={self.sub_branch_id}")
        return f"<AdmissionYear({', '.join(parts)})>"


class Semester(Base):
    """Semester within an admission year (e.g., 1, 2, 3, 4, 5, 6, 7, 8)."""
    __tablename__ = "semesters"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    admission_year_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("admission_years.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    name: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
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
    admission_year: Mapped["AdmissionYear"] = relationship(
        "AdmissionYear",
        back_populates="semesters",
    )
    sections: Mapped[List["Section"]] = relationship(
        "Section",
        back_populates="semester",
        cascade="all, delete-orphan",
        order_by="Section.name",
    )

    __table_args__ = (
        UniqueConstraint("admission_year_id", "number", name="uq_semester_year_number"),
        Index("ix_semester_admission_year_active", "admission_year_id", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<Semester(number={self.number})>"


class Section(Base):
    """Section within a semester (e.g., A, B, C)."""
    __tablename__ = "sections"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    semester_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("semesters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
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
    semester: Mapped["Semester"] = relationship(
        "Semester",
        back_populates="sections",
    )
    academic_groups: Mapped[List["AcademicGroup"]] = relationship(
        "AcademicGroup",
        back_populates="section",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint("semester_id", "name", name="uq_section_semester_name"),
        Index("ix_section_semester_active", "semester_id", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<Section(name={self.name})>"


class AcademicGroup(Base):
    """
    Composite group representing a complete academic path.
    Used for audience targeting: Program > Branch > SubBranch > AdmissionYear > Semester > Section
    """
    __tablename__ = "academic_groups"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    program_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("programs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    branch_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("branches.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    sub_branch_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sub_branches.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    admission_year_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("admission_years.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    semester_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("semesters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sections.id", ondelete="CASCADE"),
        nullable=True,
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
    is_active: Mapped[bool] = mapped_column(
        Boolean,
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
    program: Mapped["Program"] = relationship("Program")
    branch: Mapped[Optional["Branch"]] = relationship("Branch")
    sub_branch: Mapped[Optional["SubBranch"]] = relationship("SubBranch")
    admission_year: Mapped["AdmissionYear"] = relationship("AdmissionYear")
    semester: Mapped["Semester"] = relationship("Semester")
    section: Mapped[Optional["Section"]] = relationship(
        "Section",
        back_populates="academic_groups",
    )
    student_profiles: Mapped[List["StudentProfile"]] = relationship(
        "StudentProfile",
        back_populates="academic_group",
    )
    staff_assignments: Mapped[List["StaffAssignment"]] = relationship(
        "StaffAssignment",
        back_populates="academic_group",
        cascade="all, delete-orphan",
    )
    notice_audiences: Mapped[List["NoticeAudience"]] = relationship(
        "NoticeAudience",
        back_populates="academic_group",
        cascade="all, delete-orphan",
    )
    notice_deliveries: Mapped[List["NoticeDelivery"]] = relationship(
        "NoticeDelivery",
        back_populates="academic_group",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint(
            "program_id", "branch_id", "sub_branch_id",
            "admission_year_id", "semester_id", "section_id",
            name="uq_academic_group_unique"
        ),
        Index(
            "ix_academic_group_lookup",
            "program_id", "branch_id", "sub_branch_id",
            "admission_year_id", "semester_id", "section_id", "is_active"
        ),
    )

    def __repr__(self) -> str:
        return f"<AcademicGroup(name={self.name})>"