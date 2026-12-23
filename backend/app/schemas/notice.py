"""Pydantic schemas (v2) for notices."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class _BaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int


class NoticeCreate(BaseModel):
    title: str
    type: str
    content: str
    summary: str | None = None
    audience: str  # "students" / "parents" / "teachers" / "all" or comma mixes
    target_level: str | None = None  # college/course/.../subject; None/college = whole college
    target_id: int | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    deadline: datetime | None = None
    change_kind: str = "new"  # new/update/extension/cancellation/temporary_exception
    status: str | None = None  # optional; default auto (draft/scheduled/active/expired)


class NoticeUpdate(BaseModel):
    title: str | None = None
    type: str | None = None
    content: str | None = None
    summary: str | None = None
    audience: str | None = None
    target_level: str | None = None
    target_id: int | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    deadline: datetime | None = None
    change_kind: str | None = None


class NoticeRead(_BaseRead):
    title: str
    type: str
    content: str
    summary: str | None
    audience: str
    target_level: str | None
    target_id: int | None
    posted_at: datetime | None
    start_at: datetime | None
    end_at: datetime | None
    deadline: datetime | None
    status: str
    version: int
    change_kind: str
    pdf_file: str | None
    created_by: int | None


class PreviewRequest(BaseModel):
    title: str
    type: str
    audience: str
    target_level: str | None = None
    target_id: int | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    deadline: datetime | None = None


class Recipients(BaseModel):
    counts: dict[str, int]
    samples: dict[str, list[str]]


class PreviewResponse(BaseModel):
    recipients: Recipients
    computed_status: str
    start_at: datetime | None
    end_at: datetime | None
    deadline: datetime | None
