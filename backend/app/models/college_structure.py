"""College structure models.

Hierarchy (all editable by Admin without code changes):
Course > Specialization > Sub-specialization (optional) >
Admission batch > Year > Semester > Section
Plus core subjects, electives and subject groups.
"""
from sqlalchemy import (
    Boolean,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, created_at_col


class Course(Base):
    """A course offered by the college, e.g. BTech, BCA, BBA, Nursing."""
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    specializations: Mapped[list["Specialization"]] = relationship(
        back_populates="course", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Course(id={self.id}, name={self.name})>"


class Specialization(Base):
    """Specialization within a course, e.g. IT under BTech."""
    __tablename__ = "specializations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    course: Mapped["Course"] = relationship(back_populates="specializations")
    sub_specializations: Mapped[list["SubSpecialization"]] = relationship(
        back_populates="specialization", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Specialization(id={self.id}, name={self.name})>"


class SubSpecialization(Base):
    """Optional sub-specialization within a specialization."""
    __tablename__ = "sub_specializations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    specialization_id: Mapped[int] = mapped_column(
        ForeignKey("specializations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    specialization: Mapped["Specialization"] = relationship(
        back_populates="sub_specializations"
    )
    admission_batches: Mapped[list["AdmissionBatch"]] = relationship(
        back_populates="sub_specialization", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<SubSpecialization(id={self.id}, name={self.name})>"


class AdmissionBatch(Base):
    """Admission batch (year students joined), e.g. 2024 Batch."""
    __tablename__ = "admission_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sub_specialization_id: Mapped[int] = mapped_column(
        ForeignKey("sub_specializations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    sub_specialization: Mapped["SubSpecialization"] = relationship(
        back_populates="admission_batches"
    )
    years: Mapped[list["Year"]] = relationship(
        back_populates="admission_batch", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<AdmissionBatch(id={self.id}, name={self.name})>"


class Year(Base):
    """Year of study, e.g. 1st Year, 2nd Year."""
    __tablename__ = "years"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admission_batch_id: Mapped[int] = mapped_column(
        ForeignKey("admission_batches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    admission_batch: Mapped["AdmissionBatch"] = relationship(
        back_populates="years"
    )
    semesters: Mapped[list["Semester"]] = relationship(
        back_populates="year", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Year(id={self.id}, name={self.name})>"


class Semester(Base):
    """Semester within a year, e.g. Semester 1."""
    __tablename__ = "semesters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    year_id: Mapped[int] = mapped_column(
        ForeignKey("years.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    year: Mapped["Year"] = relationship(back_populates="semesters")
    sections: Mapped[list["Section"]] = relationship(
        back_populates="semester", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Semester(id={self.id}, name={self.name})>"


class Section(Base):
    """Section within a semester, e.g. Section A."""
    __tablename__ = "sections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    semester_id: Mapped[int] = mapped_column(
        ForeignKey("semesters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    semester: Mapped["Semester"] = relationship(back_populates="sections")

    def __repr__(self) -> str:
        return f"<Section(id={self.id}, name={self.name})>"


class SubjectGroup(Base):
    """A group of related subjects, e.g. Core, Electives."""
    __tablename__ = "subject_groups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)

    subjects: Mapped[list["Subject"]] = relationship(
        back_populates="group", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<SubjectGroup(id={self.id}, name={self.name})>"


class Subject(Base):
    """A subject, core or elective."""
    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    group_id: Mapped[int] = mapped_column(
        ForeignKey("subject_groups.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    subject_type: Mapped[str] = mapped_column(String(20), nullable=False)  # core / elective
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    group: Mapped["SubjectGroup"] = relationship(
        back_populates="subjects", uselist=False
    )

    def __repr__(self) -> str:
        return f"<Subject(id={self.id}, name={self.name})>"


class StudentProfile(Base):
    """Links a student user to their place in the college structure."""
    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    specialization_id: Mapped[int] = mapped_column(
        ForeignKey("specializations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    sub_specialization_id: Mapped[int] = mapped_column(
        ForeignKey("sub_specializations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    admission_batch_id: Mapped[int] = mapped_column(
        ForeignKey("admission_batches.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    year_id: Mapped[int] = mapped_column(
        ForeignKey("years.id", ondelete="SET NULL"), nullable=True, index=True
    )
    semester_id: Mapped[int] = mapped_column(
        ForeignKey("semesters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    section_id: Mapped[int] = mapped_column(
        ForeignKey("sections.id", ondelete="SET NULL"), nullable=True, index=True
    )
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    def __repr__(self) -> str:
        return f"<StudentProfile(id={self.id}, user_id={self.user_id})>"


class ParentChildLink(Base):
    """Links a parent user to one or more children, approved by Admin."""
    __tablename__ = "parent_child_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    parent_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    def __repr__(self) -> str:
        return f"<ParentChildLink(parent={self.parent_user_id}, child={self.student_user_id})>"


class StaffAssignment(Base):
    """Which classes/subjects a teacher is assigned to."""
    __tablename__ = "staff_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    staff_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    specialization_id: Mapped[int] = mapped_column(
        ForeignKey("specializations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    section_id: Mapped[int] = mapped_column(
        ForeignKey("sections.id", ondelete="SET NULL"), nullable=True, index=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def __repr__(self) -> str:
        return f"<StaffAssignment(id={self.id}, staff={self.staff_user_id})>"
