"""Bookmark schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict

from app.schemas.notice import NoticeListResponse


class BookmarkCreate(BaseModel):
    notice_id: UUID
    note: Optional[str] = Field(default=None, max_length=500)


class BookmarkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    notice_id: UUID
    note: Optional[str] = None
    created_at: datetime
    notice: Optional[NoticeListResponse] = None