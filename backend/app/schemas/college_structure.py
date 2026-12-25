"""College structure schemas."""
from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict

from app.models.college_structure import Program, Branch, SubBranch, AdmissionYear, Semester, Section, AcademicGroup


# Program Schemas
class ProgramBase(BaseModel):
    code: str = Field(min_length=1, max_length=20, pattern=r"^[A-Z0-9_-]+$")
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    has_branches: bool = True
    has_sub_branches: bool = True
    display_order: int = 0


class ProgramCreate(ProgramBase):
    pass


class ProgramUpdate(BaseModel):
    code: Optional[str] = Field(default=None, min_length=1, max_length=20, pattern=r"^[A-Z0-9_-]+$")
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    has_branches: Optional[bool] = None
    has_sub_branches: Optional[bool] = None
    is_active: Optional[bool] = None
    display_order: Optional[int] = None


class ProgramResponse(ProgramBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime


# Branch Schemas
class BranchBase(BaseModel):
    code: str = Field(min_length=1, max_length=20, pattern=r"^[A-Z0-9_-]+$")
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    has_sub_branches: bool = True
    display_order: int = 0


class BranchCreate(BranchBase):
    program_id: UUID


class BranchUpdate(BaseModel):
    code: Optional[str] = Field(default=None, min_length=1, max_length=20, pattern=r"^[A-Z0-9_-]+$")
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    has_sub_branches: Optional[bool] = None
    is_active: Optional[bool] = None
    display_order: Optional[int] = None


class BranchResponse(BranchBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    program_id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime


# SubBranch Schemas
class SubBranchBase(BaseModel):
    code: str = Field(min_length=1, max_length=20, pattern=r"^[A-Z0-9_-]+$")
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    display_order: int = 0


class SubBranchCreate(SubBranchBase):
    branch_id: UUID


class SubBranchUpdate(BaseModel):
    code: Optional[str] = Field(default=None, min_length=1, max_length=20, pattern=r"^[A-Z0-9_-]+$")
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    is_active: Optional[bool] = None
    display_order: Optional[int] = None


class SubBranchResponse(SubBranchBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    branch_id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime


# AdmissionYear Schemas
class AdmissionYearBase(BaseModel):
    year: int = Field(ge=2000, le=2100)


class AdmissionYearCreate(AdmissionYearBase):
    program_id: UUID
    branch_id: Optional[UUID] = None
    sub_branch_id: Optional[UUID] = None


class AdmissionYearUpdate(BaseModel):
    year: Optional[int] = Field(default=None, ge=2000, le=2100)
    is_active: Optional[bool] = None


class AdmissionYearResponse(AdmissionYearBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    program_id: UUID
    branch_id: Optional[UUID] = None
    sub_branch_id: Optional[UUID] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime


# Semester Schemas
class SemesterBase(BaseModel):
    number: int = Field(ge=1, le=20)
    name: Optional[str] = Field(default=None, max_length=50)


class SemesterCreate(SemesterBase):
    admission_year_id: UUID


class SemesterUpdate(BaseModel):
    number: Optional[int] = Field(default=None, ge=1, le=20)
    name: Optional[str] = Field(default=None, max_length=50)
    is_active: Optional[bool] = None


class SemesterResponse(SemesterBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    admission_year_id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime


# Section Schemas
class SectionBase(BaseModel):
    name: str = Field(min_length=1, max_length=10, pattern=r"^[A-Z0-9]+$")


class SectionCreate(SectionBase):
    semester_id: UUID


class SectionUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=10, pattern=r"^[A-Z0-9]+$")
    is_active: Optional[bool] = None


class SectionResponse(SectionBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    semester_id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime


# AcademicGroup Schemas
class AcademicGroupBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None


class AcademicGroupCreate(AcademicGroupBase):
    program_id: UUID
    branch_id: Optional[UUID] = None
    sub_branch_id: Optional[UUID] = None
    admission_year_id: UUID
    semester_id: UUID
    section_id: Optional[UUID] = None


class AcademicGroupUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class AcademicGroupResponse(AcademicGroupBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    program_id: UUID
    branch_id: Optional[UUID] = None
    sub_branch_id: Optional[UUID] = None
    admission_year_id: UUID
    semester_id: UUID
    section_id: Optional[UUID] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AcademicGroupTreeResponse(BaseModel):
    """Tree structure for college hierarchy selection."""
    model_config = ConfigDict(from_attributes=True)

    # Program level
    program_id: UUID
    program_code: str
    program_name: str
    program_has_branches: bool
    program_has_sub_branches: bool

    # Branch level (optional)
    branch_id: Optional[UUID] = None
    branch_code: Optional[str] = None
    branch_name: Optional[str] = None
    branch_has_sub_branches: Optional[bool] = None

    # SubBranch level (optional)
    sub_branch_id: Optional[UUID] = None
    sub_branch_code: Optional[str] = None
    sub_branch_name: Optional[str] = None

    # Admission Year level
    admission_year_id: UUID
    admission_year: int

    # Semester level
    semester_id: UUID
    semester_number: int
    semester_name: Optional[str] = None

    # Section level (optional)
    section_id: Optional[UUID] = None
    section_name: Optional[str] = None

    # Academic Group
    academic_group_id: UUID
    academic_group_name: str

    # Computed
    student_count: int = 0
    staff_count: int = 0