"""Notice endpoints: preview, create/publish (text or PDF), list visible, get,
update (new version, old kept), withdraw, publish draft, and private file download."""
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_active_user
from app.db.session import get_db
from app.models.notice import Notice
from app.models.user import Role, User
from app.schemas.notice import (
    NoticeCreate,
    NoticeRead,
    NoticeUpdate,
    PreviewRequest,
    PreviewResponse,
    Recipients,
)
from app.services import access, notice_service, pdf_util
from app.utils.time import compute_status, to_ist_naive

router = APIRouter(prefix="/notices", tags=["notices"])


def _load_notice(user: User, notice_id: int, db: Session) -> Notice:
    """Return the notice if the user may see it or authored it, else 404 (hide existence)."""
    notice = db.get(Notice, notice_id)
    if notice is None:
        raise HTTPException(status_code=404, detail="Not found")
    is_editor = user.role == Role.ADMIN or notice.created_by == user.id
    if is_editor or access.can_view_notice(user, notice, db):
        return notice
    raise HTTPException(status_code=404, detail="Not found")


def _authorize_create(user: User, target_level: str | None, target_id: int | None, db: Session) -> None:
    access.authorize_publish(user, target_level, target_id, db)


@router.post("/preview", response_model=PreviewResponse)
def preview(
    payload: PreviewRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """Preview recipients and dates WITHOUT saving anything."""
    recipients = access.resolve_recipients(
        payload.audience, payload.target_level, payload.target_id, db
    )
    return PreviewResponse(
        recipients=Recipients(**recipients),
        computed_status=compute_status(payload.start_at, payload.end_at),
        start_at=to_ist_naive(payload.start_at),
        end_at=to_ist_naive(payload.end_at),
        deadline=to_ist_naive(payload.deadline),
    )


@router.post("", response_model=NoticeRead, status_code=status.HTTP_201_CREATED)
def create_notice(
    payload: NoticeCreate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """Create and publish a typed notice (Admin or assigned teacher)."""
    _authorize_create(current, payload.target_level, payload.target_id, db)
    data = payload.model_dump()
    if data.get("status") not in (None, "draft"):
        data["status"] = None  # ignore unknown statuses; auto-compute otherwise
    notice = notice_service.create_notice(db, data, user_id=current.id)
    return notice


@router.post("/upload", response_model=NoticeRead, status_code=status.HTTP_201_CREATED)
async def upload_notice(
    title: str = Form(...),
    type: str = Form(...),
    audience: str = Form(...),
    content: str = Form(""),
    summary: str | None = Form(None),
    target_level: str | None = Form(None),
    target_id: int | None = Form(None),
    start_at: str | None = Form(None),
    end_at: str | None = Form(None),
    deadline: str | None = Form(None),
    change_kind: str = Form("new"),
    pdf: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """Create/publish a notice from a PDF (text extracted with PyMuPDF) and/or typed content."""
    _authorize_create(current, target_level, target_id, db)

    pdf_file = None
    text = content
    if pdf is not None and pdf.filename:
        data = await pdf.read()
        try:
            pdf_file = pdf_util.save_pdf(data, pdf.filename)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        extracted = pdf_util.extract_text(str(pdf_util.UPLOAD_DIR / pdf_file))
        text = extracted or content  # use extracted text; fall back to typed content

    data = {
        "title": title,
        "type": type,
        "content": text,
        "summary": summary,
        "audience": audience,
        "target_level": target_level,
        "target_id": target_id,
        "start_at": to_ist_naive(_parse_dt(start_at)),
        "end_at": to_ist_naive(_parse_dt(end_at)),
        "deadline": to_ist_naive(_parse_dt(deadline)),
        "change_kind": change_kind,
    }
    return notice_service.create_notice(db, data, user_id=current.id, pdf_file=pdf_file)


def _parse_dt(value: str | None):
    if not value:
        return None
    from datetime import datetime

    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


@router.get("", response_model=list[NoticeRead])
def list_notices(
    include_upcoming: bool = False,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """List notices the current user can see (audience + target + dates)."""
    return access.visible_notices_for_user(
        current, db, include_upcoming=include_upcoming
    )


@router.get("/{notice_id}", response_model=NoticeRead)
def get_notice(
    notice_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """Get one notice (only if you can see it or authored it)."""
    return _load_notice(current, notice_id, db)


@router.patch("/{notice_id}", response_model=NoticeRead)
def update_notice(
    notice_id: int,
    payload: NoticeUpdate,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """Update a notice, creating a new version and keeping the old one."""
    notice = _load_notice(current, notice_id, db)
    if current.role != Role.ADMIN and notice.created_by != current.id:
        raise HTTPException(status_code=403, detail="Not allowed to edit this notice")

    changes = payload.model_dump(exclude_unset=True)
    change_kind = changes.pop("change_kind", None) or "update"
    if (
        "audience" in changes
        or "target_level" in changes
        or "target_id" in changes
    ):
        _authorize_create(
            current,
            changes.get("target_level", notice.target_level),
            changes.get("target_id", notice.target_id),
            db,
        )
    notice_service.update_notice(db, notice, changes, current.id, change_kind)
    return notice


@router.post("/{notice_id}/withdraw", response_model=NoticeRead)
def withdraw_notice(
    notice_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """Withdraw (cancel) a notice. Old versions are kept."""
    notice = _load_notice(current, notice_id, db)
    if current.role != Role.ADMIN and notice.created_by != current.id:
        raise HTTPException(status_code=403, detail="Not allowed to withdraw this notice")
    return notice_service.withdraw_notice(db, notice)


@router.post("/{notice_id}/publish", response_model=NoticeRead)
def publish_notice(
    notice_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """Publish a draft notice."""
    notice = db.get(Notice, notice_id)
    if notice is None:
        raise HTTPException(status_code=404, detail="Not found")
    if current.role != Role.ADMIN and notice.created_by != current.id:
        raise HTTPException(status_code=403, detail="Not allowed")
    return notice_service.publish_notice(db, notice)


@router.get("/{notice_id}/file")
def download_file(
    notice_id: int,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_active_user),
):
    """Download a notice's PDF. Only users who can see the notice (or authored it)."""
    notice = _load_notice(current, notice_id, db)
    if not notice.pdf_file:
        raise HTTPException(status_code=404, detail="No file attached")
    path = pdf_util.UPLOAD_DIR / notice.pdf_file
    if not path.exists():
        raise HTTPException(status_code=404, detail="File missing")
    return FileResponse(path, media_type="application/pdf", filename=notice.pdf_file)
