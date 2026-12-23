"""Pydantic schemas (v2) for college structure entities."""
from pydantic import BaseModel, ConfigDict


class _BaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int


class CourseCreate(BaseModel):
    name: str
    code: str
    description: str | None = None
    is_active: bool = True


class CourseUpdate(BaseModel):
    name: str | None = None
    code: str | None = None
    description: str | None = None
    is_active: bool | None = None


class CourseRead(_BaseRead):
    name: str
    code: str
    description: str | None
    is_active: bool


class SpecializationCreate(BaseModel):
    course_id: int
    name: str
    code: str
    is_active: bool = True


class SpecializationUpdate(BaseModel):
    course_id: int | None = None
    name: str | None = None
    code: str | None = None
    is_active: bool | None = None


class SpecializationRead(_BaseRead):
    course_id: int
    name: str
    code: str
    is_active: bool


class SubSpecializationCreate(BaseModel):
    specialization_id: int
    name: str
    code: str
    is_active: bool = True


class SubSpecializationUpdate(BaseModel):
    specialization_id: int | None = None
    name: str | None = None
    code: str | None = None
    is_active: bool | None = None


class SubSpecializationRead(_BaseRead):
    specialization_id: int
    name: str
    code: str
    is_active: bool


class AdmissionBatchCreate(BaseModel):
    sub_specialization_id: int
    name: str
    year: int
    is_active: bool = True


class AdmissionBatchUpdate(BaseModel):
    sub_specialization_id: int | None = None
    name: str | None = None
    year: int | None = None
    is_active: bool | None = None


class AdmissionBatchRead(_BaseRead):
    sub_specialization_id: int
    name: str
    year: int
    is_active: bool


class YearCreate(BaseModel):
    admission_batch_id: int
    name: str
    is_active: bool = True


class YearUpdate(BaseModel):
    admission_batch_id: int | None = None
    name: str | None = None
    is_active: bool | None = None


class YearRead(_BaseRead):
    admission_batch_id: int
    name: str
    is_active: bool


class SemesterCreate(BaseModel):
    year_id: int
    name: str
    is_active: bool = True


class SemesterUpdate(BaseModel):
    year_id: int | None = None
    name: str | None = None
    is_active: bool | None = None


class SemesterRead(_BaseRead):
    year_id: int
    name: str
    is_active: bool


class SectionCreate(BaseModel):
    semester_id: int
    name: str
    is_active: bool = True


class SectionUpdate(BaseModel):
    semester_id: int | None = None
    name: str | None = None
    is_active: bool | None = None


class SectionRead(_BaseRead):
    semester_id: int
    name: str
    is_active: bool


class SubjectGroupCreate(BaseModel):
    name: str
    description: str | None = None


class SubjectGroupUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


class SubjectGroupRead(_BaseRead):
    name: str
    description: str | None


class SubjectCreate(BaseModel):
    course_id: int
    name: str
    code: str
    subject_type: str  # core / elective
    group_id: int | None = None
    is_active: bool = True


class SubjectUpdate(BaseModel):
    course_id: int | None = None
    name: str | None = None
    code: str | None = None
    subject_type: str | None = None
    group_id: int | None = None
    is_active: bool | None = None


class SubjectRead(_BaseRead):
    course_id: int
    group_id: int | None
    name: str
    code: str
    subject_type: str
    is_active: bool
