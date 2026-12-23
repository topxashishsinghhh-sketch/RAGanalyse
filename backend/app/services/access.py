"""Access rules: who can see which notice. This is the heart of the privacy rules.

The AI never decides access. These functions use the database (student profiles,
parent-child links, staff assignments) and do the audience + target filtering
BEFORE any search. If a notice does not pass these rules it is simply not returned,
so lists, files and links all obey the same rules.
"""
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.college_structure import (
    ParentChildLink,
    StaffAssignment,
    StudentProfile,
    Subject,
)
from app.models.notice import Notice
from app.models.user import Role, User
from app.utils.time import is_current, now_ist, to_ist_naive


def _audiences(notice: Notice) -> set[str]:
    raw = (notice.audience or "").strip().lower()
    if not raw:
        return set()
    return {p.strip() for p in raw.split(",") if p.strip()}


def _target_matches(notice: Notice, profile, db: Session) -> bool:
    """Does a student profile fall under the notice's target?"""
    level = notice.target_level
    if level is None or level == "college" or notice.target_id is None:
        return True  # college-wide (or no target)
    tid = notice.target_id
    if level == "section":
        return profile.section_id == tid
    if level == "semester":
        return profile.semester_id == tid
    if level == "year":
        return profile.year_id == tid
    if level == "admission_batch":
        return profile.admission_batch_id == tid
    if level == "sub_specialization":
        return profile.sub_specialization_id == tid
    if level == "specialization":
        return profile.specialization_id == tid
    if level == "course":
        return profile.course_id == tid
    if level == "subject":
        # A subject-level notice affects every student in the course that teaches it.
        return db.execute(
            select(Subject).where(Subject.id == tid, Subject.course_id == profile.course_id)
        ).first() is not None
    return False


def _approved_profile(db: Session, user_id: int) -> StudentProfile | None:
    return db.execute(
        select(StudentProfile).where(
            StudentProfile.user_id == user_id, StudentProfile.is_approved == True
        )
    ).scalar_one_or_none()


def notice_applies_to_student(notice: Notice, profile, db: Session) -> bool:
    aud = _audiences(notice)
    if not ({"students", "all"} & aud):
        return False
    return _target_matches(notice, profile, db)


def notice_applies_to_parent(notice: Notice, parent: User, db: Session) -> bool:
    aud = _audiences(notice)
    if not ({"parents", "all"} & aud):
        return False
    links = db.execute(
        select(ParentChildLink).where(
            ParentChildLink.parent_user_id == parent.id, ParentChildLink.is_approved == True
        )
    ).scalars().all()
    for link in links:
        child = db.get(User, link.student_user_id)
        profile = _approved_profile(db, child.id) if child else None
        if profile and _target_matches(notice, profile, db):
            return True
    return False


def notice_applies_to_teacher(notice: Notice, teacher: User, db: Session) -> bool:
    aud = _audiences(notice)
    if not ({"teachers", "all"} & aud):
        return False
    assignments = db.execute(
        select(StaffAssignment).where(
            StaffAssignment.staff_user_id == teacher.id, StaffAssignment.is_active == True
        )
    ).scalars().all()
    for a in assignments:
        level = notice.target_level
        if level is None or level == "college" or notice.target_id is None:
            return True
        tid = notice.target_id
        if level == "course" and a.course_id == tid:
            return True
        if level == "specialization" and a.specialization_id == tid:
            return True
        if level == "section" and a.section_id == tid:
            return True
    return False


def _matches_user(notice: Notice, user: User, db: Session) -> bool:
    if user.role == Role.ADMIN:
        return True
    if user.role == Role.STUDENT:
        profile = _approved_profile(db, user.id)
        return bool(profile and notice_applies_to_student(notice, profile, db))
    if user.role == Role.PARENT:
        return notice_applies_to_parent(notice, user, db)
    if user.role == Role.TEACHER:
        return notice_applies_to_teacher(notice, user, db)
    return False


def can_view_notice(user: User, notice: Notice, db: Session) -> bool:
    """Can this user see this specific notice (audience + target only, not dates)?"""
    return _matches_user(notice, user, db)


def visible_notices_for_user(
    user: User, db: Session, now=None, include_upcoming: bool = False
) -> list[Notice]:
    """Current notices the user may see (audience + target + dates).

    Expired notices (end_at in the past) are never returned as current. With
    include_upcoming=True, future scheduled notices are also included.
    """
    now = now or now_ist()
    notices = db.execute(
        select(Notice).where(Notice.status.in_(["active", "scheduled"]))
    ).scalars().all()
    result = []
    for n in notices:
        if not _matches_user(n, user, db):
            continue
        if is_current(n, now):
            result.append(n)
        elif include_upcoming and n.status == "scheduled":
            start = to_ist_naive(n.start_at)
            if start is not None and now < start:
                result.append(n)
    result.sort(key=lambda x: x.posted_at or "", reverse=True)
    return result


def resolve_recipients(
    audience: str, target_level: str | None, target_id: int | None, db: Session
) -> dict:
    """Who would see a notice with this audience/target (for the preview)."""
    fake = Notice(audience=audience, target_level=target_level, target_id=target_id)
    counts = {"students": 0, "parents": 0, "teachers": 0, "admins": 0}
    samples: dict[str, list[str]] = {"students": [], "parents": [], "teachers": []}

    profiles = db.execute(
        select(StudentProfile).where(StudentProfile.is_approved == True)
    ).scalars().all()
    for p in profiles:
        user = db.get(User, p.user_id)
        if user and user.role == Role.STUDENT and notice_applies_to_student(fake, p, db):
            counts["students"] += 1
            if len(samples["students"]) < 5:
                samples["students"].append(user.email)

    for parent in db.execute(select(User).where(User.role == Role.PARENT)).scalars():
        if notice_applies_to_parent(fake, parent, db):
            counts["parents"] += 1
            if len(samples["parents"]) < 5:
                samples["parents"].append(parent.email)

    for teacher in db.execute(select(User).where(User.role == Role.TEACHER)).scalars():
        if notice_applies_to_teacher(fake, teacher, db):
            counts["teachers"] += 1
            if len(samples["teachers"]) < 5:
                samples["teachers"].append(teacher.email)

    counts["admins"] = len(
        db.execute(select(User).where(User.role == Role.ADMIN)).scalars().all()
    )
    return {"counts": counts, "samples": samples}


def authorize_publish(user: User, target_level: str | None, target_id: int | None, db: Session) -> None:
    """Raise 403 if this user may not publish to this target."""
    if user.role == Role.ADMIN:
        return
    if user.role == Role.TEACHER:
        if target_level is None or target_level == "college":
            return
        assignments = db.execute(
            select(StaffAssignment).where(
                StaffAssignment.staff_user_id == user.id, StaffAssignment.is_active == True
            )
        ).scalars().all()
        for a in assignments:
            if target_level == "course" and a.course_id == target_id:
                return
            if target_level == "specialization" and a.specialization_id == target_id:
                return
            if target_level == "section" and a.section_id == target_id:
                return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only publish to your assigned classes",
        )
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Only admins or teachers can publish notices",
    )
