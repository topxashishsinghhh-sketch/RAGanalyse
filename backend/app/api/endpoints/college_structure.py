"""Endpoints for college structure (Admin edits, any logged-in user reads)."""
from fastapi import APIRouter

from app.models.college_structure import (
    AdmissionBatch,
    Course,
    Section,
    Semester,
    Specialization,
    Subject,
    SubjectGroup,
    SubSpecialization,
    Year,
)
from app.schemas.college_structure import (
    AdmissionBatchCreate,
    AdmissionBatchRead,
    AdmissionBatchUpdate,
    CourseCreate,
    CourseRead,
    CourseUpdate,
    SectionCreate,
    SectionRead,
    SectionUpdate,
    SemesterCreate,
    SemesterRead,
    SemesterUpdate,
    SpecializationCreate,
    SpecializationRead,
    SpecializationUpdate,
    SubjectCreate,
    SubjectGroupCreate,
    SubjectGroupRead,
    SubjectGroupUpdate,
    SubjectRead,
    SubjectUpdate,
    SubSpecializationCreate,
    SubSpecializationRead,
    SubSpecializationUpdate,
    YearCreate,
    YearRead,
    YearUpdate,
)
from app.utils.crud import add_crud

router = APIRouter(prefix="/college-structure", tags=["college structure"])

add_crud(router, "/courses", "course", Course, CourseCreate, CourseRead, CourseUpdate)
add_crud(router, "/specializations", "specialization", Specialization, SpecializationCreate, SpecializationRead, SpecializationUpdate)
add_crud(router, "/sub-specializations", "sub_specialization", SubSpecialization, SubSpecializationCreate, SubSpecializationRead, SubSpecializationUpdate)
add_crud(router, "/admission-batches", "admission_batch", AdmissionBatch, AdmissionBatchCreate, AdmissionBatchRead, AdmissionBatchUpdate)
add_crud(router, "/years", "year", Year, YearCreate, YearRead, YearUpdate)
add_crud(router, "/semesters", "semester", Semester, SemesterCreate, SemesterRead, SemesterUpdate)
add_crud(router, "/sections", "section", Section, SectionCreate, SectionRead, SectionUpdate)
add_crud(router, "/subject-groups", "subject_group", SubjectGroup, SubjectGroupCreate, SubjectGroupRead, SubjectGroupUpdate)
add_crud(router, "/subjects", "subject", Subject, SubjectCreate, SubjectRead, SubjectUpdate)
