"""Tests for Phase 3: publishing, audience/access rules, versions, dates, PDF.

Covers the MUST PASS rules:
- BCA notices never reach BTech
- Section A notices never reach Section B
- Parents see only their linked children's shared notices
- Start/end times work exactly; expired never shown as current
- Updates create a new version and keep the old; withdraw hides
- PDF upload extracts text; file download respects the same access rules
"""
import os
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import pymupdf
from app.core.security import hash_password
from app.db.session import enable_fk, get_db
from app.main import app
from app.models.base import Base
from app.models.college_structure import (
    AdmissionBatch,
    Course,
    Section,
    Semester,
    Specialization,
    StaffAssignment,
    StudentProfile,
    SubSpecialization,
    Year,
)
from app.models.notice import NoticeVersion
from app.models.user import User

TEST_DB = "./test_notices.db"


def build_engine():
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    engine = create_engine(f"sqlite:///{TEST_DB}")
    enable_fk(engine)
    Base.metadata.create_all(engine)
    return engine


def _seed(engine):
    with Session(engine) as db:
        admin = User(email="admin@t.com", hashed_password=hash_password("Admin123!"),
                     full_name="Admin", role="admin", is_verified=True)
        teacher = User(email="teacher@t.com", hashed_password=hash_password("Teacher123!"),
                       full_name="Teacher", role="teacher", is_verified=True)
        student_a = User(email="a@t.com", hashed_password=hash_password("Student123!"),
                         full_name="Student A", role="student", is_verified=True)
        student_b = User(email="b@t.com", hashed_password=hash_password("Student123!"),
                         full_name="Student B", role="student", is_verified=True)
        student_c = User(email="c@t.com", hashed_password=hash_password("Student123!"),
                         full_name="Student C (BCA)", role="student", is_verified=True)
        parent = User(email="parent@t.com", hashed_password=hash_password("Parent123!"),
                      full_name="Parent", role="parent", is_verified=True)
        db.add_all([admin, teacher, student_a, student_b, student_c, parent])
        db.flush()

        # BTech > IT > General > 2024 batch > 1st Year > Sem 1 > Section A / B
        btech = Course(name="BTech", code="BTECH")
        bca = Course(name="BCA", code="BCA")
        db.add_all([btech, bca])
        db.flush()
        it = Specialization(course_id=btech.id, name="IT", code="IT")
        bca_spec = Specialization(course_id=bca.id, name="General", code="GEN")
        db.add_all([it, bca_spec])
        db.flush()
        it_sub = SubSpecialization(specialization_id=it.id, name="General", code="GEN")
        bca_sub = SubSpecialization(specialization_id=bca_spec.id, name="General", code="GEN")
        db.add_all([it_sub, bca_sub])
        db.flush()
        batch = AdmissionBatch(sub_specialization_id=it_sub.id, name="2024 Batch", year=2024)
        bca_batch = AdmissionBatch(sub_specialization_id=bca_sub.id, name="2023 Batch", year=2023)
        db.add_all([batch, bca_batch])
        db.flush()
        year = Year(admission_batch_id=batch.id, name="1st Year")
        bca_year = Year(admission_batch_id=bca_batch.id, name="1st Year")
        db.add_all([year, bca_year])
        db.flush()
        sem = Semester(year_id=year.id, name="Semester 1")
        bca_sem = Semester(year_id=bca_year.id, name="Semester 1")
        db.add_all([sem, bca_sem])
        db.flush()
        sec_a = Section(semester_id=sem.id, name="Section A")
        sec_b = Section(semester_id=sem.id, name="Section B")
        sec_bca = Section(semester_id=bca_sem.id, name="Section X")
        db.add_all([sec_a, sec_b, sec_bca])
        db.flush()
        # Capture integer IDs now so the returned dict does not hold detached ORM objects
        ids = {"sec_a": sec_a.id, "sec_b": sec_b.id, "sec_bca": sec_bca.id,
               "btech": btech.id, "bca": bca.id}

        # Student profiles (approved)
        db.add_all([
            StudentProfile(user_id=student_a.id, course_id=btech.id, specialization_id=it.id,
                           sub_specialization_id=it_sub.id, admission_batch_id=batch.id,
                           year_id=year.id, semester_id=sem.id, section_id=sec_a.id, is_approved=True),
            StudentProfile(user_id=student_b.id, course_id=btech.id, specialization_id=it.id,
                           sub_specialization_id=it_sub.id, admission_batch_id=batch.id,
                           year_id=year.id, semester_id=sem.id, section_id=sec_b.id, is_approved=True),
            StudentProfile(user_id=student_c.id, course_id=bca.id, specialization_id=bca_spec.id,
                           sub_specialization_id=bca_sub.id, admission_batch_id=bca_batch.id,
                           year_id=bca_year.id, semester_id=bca_sem.id, section_id=sec_bca.id, is_approved=True),
            StudentProfile(user_id=parent.id, is_approved=False),  # parent has no student profile
        ])
        # Parent linked to student_a (approved)
        from app.models.college_structure import ParentChildLink
        db.add(ParentChildLink(parent_user_id=parent.id, student_user_id=student_a.id, is_approved=True))
        # Teacher assigned to Section A
        db.add(StaffAssignment(staff_user_id=teacher.id, course_id=btech.id,
                               specialization_id=it.id, section_id=sec_a.id, is_active=True))
        db.commit()
        return ids


@pytest.fixture
def ctx():
    engine = build_engine()
    ids = _seed(engine)

    def override_get_db():
        db = Session(engine)
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield SimpleNamespace(client=c, engine=engine, ids=ids)
    app.dependency_overrides.clear()
    engine.dispose()
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)


def h(ctx, email, password):
    r = ctx.client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def make_notice(ctx, admin_h, **fields):
    payload = {
        "title": fields.get("title", "Notice"),
        "type": fields.get("type", "update"),
        "content": fields.get("content", "Content"),
        "audience": fields.get("audience", "students"),
        "target_level": fields.get("target_level", "college"),
        "target_id": fields.get("target_id"),
    }
    if "start_at" in fields:
        payload["start_at"] = fields["start_at"]
    if "end_at" in fields:
        payload["end_at"] = fields["end_at"]
    r = ctx.client.post("/api/v1/notices", headers=admin_h, json=payload)
    assert r.status_code == 201, r.text
    return r.json()


def list_titles(ctx, h, include_upcoming=False):
    r = ctx.client.get("/api/v1/notices", headers=h,
                      params={"include_upcoming": str(include_upcoming).lower()})
    assert r.status_code == 200, r.text
    return [n["title"] for n in r.json()]


# ---------- MUST PASS: Section isolation ----------
def test_section_a_notice_not_visible_to_section_b(ctx):
    admin_h = h(ctx, "admin@t.com", "Admin123!")
    make_notice(ctx, admin_h, title="Section A Only", audience="students",
                target_level="section", target_id=ctx.ids["sec_a"])
    a_h = h(ctx, "a@t.com", "Student123!")
    b_h = h(ctx, "b@t.com", "Student123!")
    assert "Section A Only" in list_titles(ctx, a_h)
    assert "Section A Only" not in list_titles(ctx, b_h)


def test_section_b_notice_not_visible_to_section_a(ctx):
    admin_h = h(ctx, "admin@t.com", "Admin123!")
    make_notice(ctx, admin_h, title="Section B Only", audience="students",
                target_level="section", target_id=ctx.ids["sec_b"])
    a_h = h(ctx, "a@t.com", "Student123!")
    b_h = h(ctx, "b@t.com", "Student123!")
    assert "Section B Only" in list_titles(ctx, b_h)
    assert "Section B Only" not in list_titles(ctx, a_h)


def test_bca_notice_never_reaches_btech(ctx):
    admin_h = h(ctx, "admin@t.com", "Admin123!")
    make_notice(ctx, admin_h, title="BCA Only Notice", audience="students",
                target_level="course", target_id=ctx.ids["bca"])
    btech_h = h(ctx, "b@t.com", "Student123!")   # BTech student
    assert "BCA Only Notice" not in list_titles(ctx, btech_h)


def test_btech_notice_not_visible_to_bca(ctx):
    admin_h = h(ctx, "admin@t.com", "Admin123!")
    make_notice(ctx, admin_h, title="BTech Only Notice", audience="students",
                target_level="course", target_id=ctx.ids["btech"])
    btech_h = h(ctx, "b@t.com", "Student123!")
    bca_h = h(ctx, "c@t.com", "Student123!")
    assert "BTech Only Notice" in list_titles(ctx, btech_h)
    assert "BTech Only Notice" not in list_titles(ctx, bca_h)


def test_college_notice_visible_to_all_students(ctx):
    admin_h = h(ctx, "admin@t.com", "Admin123!")
    make_notice(ctx, admin_h, title="College Wide", audience="students", target_level="college")
    a_h = h(ctx, "a@t.com", "Student123!")
    b_h = h(ctx, "b@t.com", "Student123!")
    assert "College Wide" in list_titles(ctx, a_h)
    assert "College Wide" in list_titles(ctx, b_h)


# ---------- MUST PASS: parent only linked children ----------
def test_parent_sees_only_linked_children_shared_notices(ctx):
    admin_h = h(ctx, "admin@t.com", "Admin123!")
    # Parents-audience notice for Section A (parent's linked child is in Section A)
    make_notice(ctx, admin_h, title="Parent A Section", audience="parents",
                target_level="section", target_id=ctx.ids["sec_a"])
    # Parents-audience notice for Section B (parent NOT linked to a B child)
    make_notice(ctx, admin_h, title="Parent B Section", audience="parents",
                target_level="section", target_id=ctx.ids["sec_b"])
    # Students-audience college notice (parent should NOT see: audience is not parents/all)
    make_notice(ctx, admin_h, title="Students College", audience="students", target_level="college")

    p_h = h(ctx, "parent@t.com", "Parent123!")
    titles = list_titles(ctx, p_h)
    assert "Parent A Section" in titles
    assert "Parent B Section" not in titles
    assert "Students College" not in titles


# ---------- MUST PASS: exact start/end times ----------
def test_dates_exact_and_expired_not_current(ctx):
    from datetime import timedelta
    from app.utils.time import now_ist

    now = now_ist()
    admin_h = h(ctx, "admin@t.com", "Admin123!")
    # Future start -> scheduled, not current (but upcoming)
    make_notice(ctx, admin_h, title="Future Notice", audience="students",
                target_level="college",
                start_at=(now + timedelta(days=1)).isoformat(),
                end_at=(now + timedelta(days=10)).isoformat())
    # Past end -> expired, never current
    make_notice(ctx, admin_h, title="Expired Notice", audience="students",
                target_level="college",
                start_at=(now - timedelta(days=20)).isoformat(),
                end_at=(now - timedelta(days=10)).isoformat())
    # Currently active
    make_notice(ctx, admin_h, title="Active Notice", audience="students",
                target_level="college",
                start_at=(now - timedelta(days=1)).isoformat(),
                end_at=(now + timedelta(days=1)).isoformat())

    s_h = h(ctx, "a@t.com", "Student123!")
    current = list_titles(ctx, s_h)
    assert "Active Notice" in current
    assert "Expired Notice" not in current
    assert "Future Notice" not in current
    upcoming = list_titles(ctx, s_h, include_upcoming=True)
    assert "Future Notice" in upcoming


# ---------- versioning / withdraw ----------
def test_update_creates_new_version_and_keeps_old(ctx):
    admin_h = h(ctx, "admin@t.com", "Admin123!")
    n = make_notice(ctx, admin_h, title="Versioned", content="Original text",
                    audience="students", target_level="college")
    r = ctx.client.patch(f"/api/v1/notices/{n['id']}", headers=admin_h,
                        json={"content": "Updated text", "change_kind": "update"})
    assert r.status_code == 200
    assert r.json()["version"] == 2
    assert r.json()["content"] == "Updated text"
    # Old version kept in the DB
    with Session(ctx.engine) as db:
        versions = db.query(NoticeVersion).filter(NoticeVersion.notice_id == n["id"]).all()
    assert len(versions) == 1
    assert versions[0].content == "Original text"
    assert versions[0].version_number == 1


def test_withdraw_hides_notice(ctx):
    admin_h = h(ctx, "admin@t.com", "Admin123!")
    n = make_notice(ctx, admin_h, title="Will Withdraw", audience="students", target_level="college")
    s_h = h(ctx, "a@t.com", "Student123!")
    assert "Will Withdraw" in list_titles(ctx, s_h)
    r = ctx.client.post(f"/api/v1/notices/{n['id']}/withdraw", headers=admin_h)
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"
    assert "Will Withdraw" not in list_titles(ctx, s_h)


# ---------- preview ----------
def test_preview_counts_recipients(ctx):
    admin_h = h(ctx, "admin@t.com", "Admin123!")
    r = ctx.client.post("/api/v1/notices/preview", headers=admin_h, json={
        "title": "Preview me", "type": "update", "audience": "students",
        "target_level": "section", "target_id": ctx.ids["sec_a"],
    })
    assert r.status_code == 200
    counts = r.json()["recipients"]["counts"]
    # Only student_a is in Section A (student_b is Section B)
    assert counts["students"] == 1


# ---------- PDF + private file access ----------
def _pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_pdf_upload_extracts_text_and_file_access_is_restricted(ctx):
    admin_h = h(ctx, "admin@t.com", "Admin123!")
    pdf = _pdf_bytes("Section A secret exam content XYZ")
    r = ctx.client.post(
        "/api/v1/notices/upload",
        headers=admin_h,
        data={
            "title": "Uploaded Exam", "type": "exam", "audience": "students",
            "target_level": "section", "target_id": str(ctx.ids["sec_a"]),
        },
        files={"pdf": ("exam.pdf", pdf, "application/pdf")},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert "Section A secret exam content XYZ" in body["content"]
    assert body["pdf_file"] is not None
    notice_id = body["id"]

    a_h = h(ctx, "a@t.com", "Student123!")
    b_h = h(ctx, "b@t.com", "Student123!")
    # Section A student can download the file
    fa = ctx.client.get(f"/api/v1/notices/{notice_id}/file", headers=a_h)
    assert fa.status_code == 200 and fa.headers["content-type"] == "application/pdf"
    # Section B student CANNOT (same access rule as lists/links)
    fb = ctx.client.get(f"/api/v1/notices/{notice_id}/file", headers=b_h)
    assert fb.status_code == 404
