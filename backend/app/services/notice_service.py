"""Notice create/update/withdraw/publish with version history."""
from sqlalchemy.orm import Session

from app.models.notice import Notice, NoticeVersion
from app.utils.time import compute_status, now_ist, to_ist_naive


def _status_for(start_at, end_at, now) -> str:
    return compute_status(to_ist_naive(start_at), to_ist_naive(end_at), now)


def create_notice(
    db: Session, data: dict, user_id: int, pdf_file: str | None = None
) -> Notice:
    """Create a notice. posted_at is automatic. Returns the notice."""
    now = now_ist()
    status = data.get("status")
    if status == "draft":
        notice = Notice(
            title=data["title"],
            type=data["type"],
            content=data["content"],
            summary=data.get("summary"),
            audience=data["audience"],
            target_level=data.get("target_level"),
            target_id=data.get("target_id"),
            start_at=to_ist_naive(data.get("start_at")),
            end_at=to_ist_naive(data.get("end_at")),
            deadline=to_ist_naive(data.get("deadline")),
            change_kind=data.get("change_kind", "new"),
            pdf_file=pdf_file,
            created_by=user_id,
            status="draft",
            version=1,
            posted_at=None,
        )
    else:
        notice = Notice(
            title=data["title"],
            type=data["type"],
            content=data["content"],
            summary=data.get("summary"),
            audience=data["audience"],
            target_level=data.get("target_level"),
            target_id=data.get("target_id"),
            start_at=to_ist_naive(data.get("start_at")),
            end_at=to_ist_naive(data.get("end_at")),
            deadline=to_ist_naive(data.get("deadline")),
            change_kind=data.get("change_kind", "new"),
            pdf_file=pdf_file,
            created_by=user_id,
            status=_status_for(data.get("start_at"), data.get("end_at"), now),
            version=1,
            posted_at=now,
        )
    db.add(notice)
    db.commit()
    db.refresh(notice)
    return notice


def update_notice(
    db: Session, notice: Notice, changes: dict, user_id: int, change_kind: str
) -> Notice:
    """Update a notice, keeping the previous content in notice_versions."""
    # Keep the old content as a version before changing it.
    db.add(
        NoticeVersion(
            notice_id=notice.id,
            version_number=notice.version,
            title=notice.title,
            content=notice.content,
            summary=notice.summary,
            created_by=user_id,
        )
    )
    for key, value in changes.items():
        if key in ("start_at", "end_at", "deadline"):
            value = to_ist_naive(value)
        setattr(notice, key, value)
    notice.version += 1
    notice.change_kind = change_kind
    notice.status = _status_for(notice.start_at, notice.end_at, now_ist())
    db.commit()
    db.refresh(notice)
    return notice


def publish_notice(db: Session, notice: Notice) -> Notice:
    """Publish a draft: set the computed status and the automatic posted time."""
    now = now_ist()
    notice.status = _status_for(notice.start_at, notice.end_at, now)
    if notice.posted_at is None:
        notice.posted_at = now
    db.commit()
    db.refresh(notice)
    return notice


def withdraw_notice(db: Session, notice: Notice) -> Notice:
    """Withdraw (cancel) a notice. Old versions are kept."""
    notice.status = "cancelled"
    db.commit()
    db.refresh(notice)
    return notice
