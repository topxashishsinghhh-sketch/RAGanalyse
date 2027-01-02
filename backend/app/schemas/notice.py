"""Notice schemas."""
from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict, field_validator

from app.models.notice import NoticeType, NoticeStatus
from app.schemas.college_structure import AcademicGroupResponse


class NoticeBase(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    type: NoticeType
    content: str = Field(min_length=1)
    summary: Optional[str] = None
    is_for_all_students: bool = False
    valid_from: datetime
    valid_until: Optional[datetime] = None
    action_deadline: Optional[datetime] = None
    is_until_replaced: bool = False

    @field_validator("valid_until")
    @classmethod
    def validate_valid_until(cls, v: Optional[datetime], info) -> Optional[datetime]:
        if v is not None and info.data.get("valid_from") and v < info.data["valid_from"]:
            raise ValueError("valid_until must be after valid_from")
        return v

    @field_validator("action_deadline")
    @classmethod
    def validate_action_deadline(cls, v: Optional[datetime], info) -> Optional[datetime]:
        if v is not None and info.data.get("valid_until") and v > info.data["valid_until"]:
            raise ValueError("action_deadline must be before or equal to valid_until")
        if v is not None and info.data.get("is_until_replaced") and info.data["is_until_replaced"]:
            raise ValueError("action_deadline not allowed when is_until_replaced is true")
        return v


class NoticeCreate(NoticeBase):
    academic_group_ids: List[UUID] = Field(default_factory=list)
    replaces_notice_id: Optional[UUID] = None

    @field_validator("academic_group_ids")
    @classmethod
    def validate_audience(cls, v: List[UUID], info) -> List[UUID]:
        if info.data.get("is_for_all_students") and v:
            raise ValueError("academic_group_ids must be empty when is_for_all_students is true")
        # Note: group notices must have audience, but this is validated at publish time
        # to allow draft creation without audience
        return v


class NoticeUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=500)
    type: Optional[NoticeType] = None
    content: Optional[str] = Field(default=None, min_length=1)
    summary: Optional[str] = None
    is_for_all_students: Optional[bool] = None
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    action_deadline: Optional[datetime] = None
    is_until_replaced: Optional[bool] = None
    academic_group_ids: Optional[List[UUID]] = None


class NoticeResponse(NoticeBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_file_path: Optional[str] = None
    source_file_name: Optional[str] = None
    page_count: Optional[int] = None
    posted_at: datetime
    status: NoticeStatus
    replaces_notice_id: Optional[UUID] = None
    replaced_by_notice_id: Optional[UUID] = None
    cancelled_at: Optional[datetime] = None
    cancellation_reason: Optional[str] = None
    created_by: UUID
    updated_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime
    published_at: Optional[datetime] = None
    audiences: List["NoticeAudienceResponse"] = []


class NoticeListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    type: NoticeType
    summary: Optional[str] = None
    is_for_all_students: bool
    posted_at: datetime
    valid_from: datetime
    valid_until: Optional[datetime] = None
    action_deadline: Optional[datetime] = None
    status: NoticeStatus
    created_at: datetime
    published_at: Optional[datetime] = None


class NoticeAudienceBase(BaseModel):
    academic_group_id: UUID


class NoticeAudienceCreate(NoticeAudienceBase):
    pass


class NoticeAudienceResponse(NoticeAudienceBase):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    notice_id: UUID
    created_at: datetime
    academic_group: Optional[AcademicGroupResponse] = None


class NoticeHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    notice_id: UUID
    changed_by: UUID
    field_name: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    change_type: str
    description: Optional[str] = None
    created_at: datetime


# Publishing workflow schemas
class NoticePublishRequest(BaseModel):
    """Request to publish a notice after confirmation."""
    notice_id: UUID
    confirmed_type: NoticeType
    confirmed_audience: List[UUID] = Field(default_factory=list)
    confirmed_valid_from: datetime
    confirmed_valid_until: Optional[datetime] = None
    confirmed_action_deadline: Optional[datetime] = None
    confirmed_is_until_replaced: bool = False


class NoticeExtendRequest(BaseModel):
    """Request to extend a notice's validity."""
    notice_id: UUID
    new_valid_until: datetime
    reason: str = Field(min_length=1, max_length=500)


class NoticeReplaceRequest(BaseModel):
    """Request to replace a notice with a new version."""
    original_notice_id: UUID
    new_notice: NoticeCreate
    replacement_reason: str = Field(min_length=1, max_length=500)


class NoticeCancelRequest(BaseModel):
    """Request to cancel a notice."""
    notice_id: UUID
    reason: str = Field(min_length=1, max_length=500)


class NoticeForwardRequest(BaseModel):
    """Request to forward a notice to additional groups."""
    original_notice_id: UUID
    note: str = Field(min_length=1, max_length=1000)
    academic_group_ids: List[UUID] = Field(min_length=1)
    task_due_date: Optional[datetime] = None


# Search and RAG schemas
class NoticeSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    type: Optional[NoticeType] = None
    date: Optional[datetime] = None  # Default: now
    include_expired: bool = False
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class MatchedChunk(BaseModel):
    text: str
    chunk_index: int
    page_number: Optional[int] = None
    similarity: float
    rerank_score: float


class NoticeSearchResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    notice: NoticeResponse
    relevance_score: float
    matched_chunks: List[str] = []
    sources: List[MatchedChunk] = []


class NoticeCitation(BaseModel):
    """Citation for AI answer."""
    notice_id: UUID
    notice_title: str
    notice_type: NoticeType
    clause: str
    page_number: Optional[int] = None
    chunk_index: int
    valid_from: datetime
    valid_until: Optional[datetime] = None
    relevance_score: float
    source_number: int = 0
    file_name: Optional[str] = None
    similarity: float = 0.0


class NoticeCitedAnswer(BaseModel):
    """AI answer with citations."""
    answer: str
    citations: List[NoticeCitation]
    confidence: float
    query_date: datetime
    filters_applied: dict
    not_found: bool = False
    pipeline: dict = {}


# Update forward references
NoticeResponse.model_rebuild()