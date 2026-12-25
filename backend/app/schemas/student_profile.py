"""Student profile schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict

from app.schemas.college_structure import AcademicGroupResponse
from app.models.student_profile import ProfileStatus


class StudentProfileBase(BaseModel):
    academic_group_id: UUID


class StudentProfileCreate(StudentProfileBase):
    roll_number: Optional[str] = Field(default=None, max_length=50)
    registration_number: Optional[str] = Field(default=None, max_length=50)


class StudentProfileUpdate(BaseModel):
    academic_group_id: Optional[UUID] = None
    roll_number: Optional[str] = Field(default=None, max_length=50)
    registration_number: Optional[str] = Field(default=None, max_length=50)


class StudentProfileResponse(StudentProfileBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    status: ProfileStatus
    roll_number: Optional[str] = None
    registration_number: Optional[str] = None
    approved_by: Optional[UUID] = None
    approved_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    academic_group: Optional[AcademicGroupResponse] = None


class StudentProfileApprovalRequest(BaseModel):
    profile_id: UUID
    action: str = Field(pattern=r"^(approve|reject)$")
    rejection_reason: Optional[str] = Field(default=None, max_length=500)