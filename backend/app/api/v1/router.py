"""API v1 router - aggregates all endpoint routers."""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    users,
    programs,
    branches,
    sub_branches,
    admission_years,
    semesters,
    sections,
    academic_groups,
    notices,
    student_profiles,
    staff_assignments,
    bookmarks,
    folders,
    tags,
    search,
)

api_router = APIRouter()

# Auth
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])

# Users
api_router.include_router(users.router, prefix="/users", tags=["Users"])

# College Structure
api_router.include_router(programs.router, prefix="/programs", tags=["Programs"])
api_router.include_router(branches.router, prefix="/branches", tags=["Branches"])
api_router.include_router(sub_branches.router, prefix="/sub-branches", tags=["Sub-Branches"])
api_router.include_router(admission_years.router, prefix="/admission-years", tags=["Admission Years"])
api_router.include_router(semesters.router, prefix="/semesters", tags=["Semesters"])
api_router.include_router(sections.router, prefix="/sections", tags=["Sections"])
api_router.include_router(academic_groups.router, prefix="/academic-groups", tags=["Academic Groups"])

# Notices
api_router.include_router(notices.router, prefix="/notices", tags=["Notices"])

# Student Profiles
api_router.include_router(student_profiles.router, prefix="/student-profiles", tags=["Student Profiles"])

# Staff Assignments
api_router.include_router(staff_assignments.router, prefix="/staff-assignments", tags=["Staff Assignments"])

# Student Personal Organization
api_router.include_router(bookmarks.router, prefix="/bookmarks", tags=["Bookmarks"])
api_router.include_router(folders.router, prefix="/folders", tags=["Folders"])
api_router.include_router(tags.router, prefix="/tags", tags=["Tags"])

# Search & RAG
api_router.include_router(search.router, prefix="/search", tags=["Search"])