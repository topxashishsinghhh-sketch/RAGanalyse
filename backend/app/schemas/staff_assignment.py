"""Staff assignment schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict

from app.schemas.college_structure import AcademicGroupResponse
from app.schemas.user import UserResponse


class StaffAssignmentBase(BaseModel):
    staff_id: UUID
    academic_group_id: UUID
    can_publish: bool = True


class StaffAssignmentCreate(StaffAssignmentBase):
    pass


class StaffAssignmentUpdate(BaseModel):
    can_publish: Optional[bool] = None
    is_active: Optional[bool] = None


class StaffAssignmentResponse(StaffAssignmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    assigned_by: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime
    staff: Optional[UserResponse] = None
    academic_group: Optional[AcademicGroupResponse] = None