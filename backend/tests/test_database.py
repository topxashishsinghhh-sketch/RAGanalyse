"""Tests for the Phase 1 database foundation.

These tests run against a throwaway SQLite file (test_policytime.db) and check
that tables, FTS5 search, and section-level data isolation all work.
"""
import os

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.models.base import Base
from app.models.college_structure import Section, Semester
from app.models.notice import Notice
from app.models.user import User


TEST_DB = "./test_policytime.db"


def _fresh_engine():
    """Create a fresh engine pointed at a temp SQLite file."""
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    engine = create_engine(f"sqlite:///{TEST_DB}")
    Base.metadata.create_all(engine)
    # Create the FTS5 index and triggers (same SQL as session.init_db)
    with engine.connect() as conn:
        conn.execute(
            text(
                "CREATE VIRTUAL TABLE IF NOT EXISTS notice_fts "
                "USING fts5(title, content, content=notices, content_rowid=id)"
            )
        )
        conn.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS notices_ai AFTER INSERT ON notices BEGIN "
                "INSERT INTO notice_fts(rowid, title, content) "
                "VALUES (new.id, new.title, new.content); END"
            )
        )
        conn.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS notices_ad AFTER DELETE ON notices BEGIN "
                "INSERT INTO notice_fts(notice_fts, rowid, title, content) "
                "VALUES ('delete', old.id, old.title, old.content); END"
            )
        )
        conn.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS notices_au AFTER UPDATE ON notices BEGIN "
                "INSERT INTO notice_fts(notice_fts, rowid, title, content) "
                "VALUES ('delete', old.id, old.title, old.content); "
                "INSERT INTO notice_fts(rowid, title, content) "
                "VALUES (new.id, new.title, new.content); END"
            )
        )
        conn.commit()
    return engine


def test_tables_created():
    """All expected tables exist after init."""
    engine = _fresh_engine()
    try:
        with engine.connect() as conn:
            rows = conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table'")
            ).fetchall()
            names = {r[0] for r in rows}
    finally:
        engine.dispose()
    for expected in [
        "users", "courses", "specializations", "sub_specializations",
        "admission_batches", "years", "semesters", "sections",
        "student_profiles", "parent_child_links", "staff_assignments",
        "subject_groups", "subjects", "notices", "notice_versions",
        "audit_logs", "notice_fts",
    ]:
        assert expected in names, f"Missing table: {expected}"


def test_fts5_keyword_search():
    """FTS5 returns notices matching a keyword."""
    engine = _fresh_engine()
    try:
        with Session(engine) as db:
            db.add_all([
                Notice(title="Exam Schedule", type="exam", content="Mid-term exams start Monday", audience="students", status="active"),
                Notice(title="Library Rule", type="rule", content="Silence is required in the library", audience="students", status="active"),
            ])
            db.commit()
        with engine.connect() as conn:
            result = conn.execute(
                text("SELECT title FROM notice_fts WHERE notice_fts MATCH :q"),
                {"q": "exam"},
            ).fetchall()
            titles = {r[0] for r in result}
    finally:
        engine.dispose()
    assert "Exam Schedule" in titles
    assert "Library Rule" not in titles


def test_section_notice_isolation():
    """A Section A notice and a Section B notice are distinct rows."""
    from app.models.college_structure import (
        AdmissionBatch, Course, Specialization, SubSpecialization, Year,
    )
    engine = _fresh_engine()
    try:
        with Session(engine) as db:
            course = Course(name="BTech", code="BTECH")
            spec = Specialization(course=course, name="IT", code="IT")
            sub = SubSpecialization(specialization=spec, name="Gen", code="GEN")
            batch = AdmissionBatch(sub_specialization=sub, name="2024 Batch", year=2024)
            year = Year(admission_batch=batch, name="1st Year")
            sem = Semester(year=year, name="Semester 1")
            db.add(course)
            db.flush()
            db.add_all([spec, sub, batch, year, sem])
            db.flush()
            sec_a = Section(semester=sem, name="Section A")
            sec_b = Section(semester=sem, name="Section B")
            db.add_all([sec_a, sec_b])
            db.flush()
            id_a = sec_a.id
            id_b = sec_b.id
            db.add_all([
                Notice(title="Section A Notice", type="exam", content="For section A only", audience="students",
                       target_level="section", target_id=id_a, status="active"),
                Notice(title="Section B Notice", type="update", content="For section B only", audience="students",
                       target_level="section", target_id=id_b, status="active"),
            ])
            db.commit()
        with Session(engine) as db:
            notices = db.query(Notice).all()
            by_title = {n.title: n.target_id for n in notices}
    finally:
        engine.dispose()
    assert by_title["Section A Notice"] == id_a
    assert by_title["Section B Notice"] == id_b
    assert id_a != id_b


def test_user_roles():
    """Users can be created with admin, teacher, student, parent roles."""
    engine = _fresh_engine()
    try:
        with Session(engine) as db:
            db.add_all([
                User(email="a@x.com", hashed_password="x", full_name="Admin User", role="admin"),
                User(email="t@x.com", hashed_password="x", full_name="Teacher User", role="teacher"),
                User(email="s@x.com", hashed_password="x", full_name="Student User", role="student"),
                User(email="p@x.com", hashed_password="x", full_name="Parent User", role="parent"),
            ])
            db.commit()
        with Session(engine) as db:
            roles = {u.role for u in db.query(User).all()}
    finally:
        engine.dispose()
    assert roles == {"admin", "teacher", "student", "parent"}


def test_expired_notice_not_current():
    """A notice whose end_at is in the past should not count as current."""
    from datetime import datetime, timedelta
    engine = _fresh_engine()
    try:
        with Session(engine) as db:
            db.add(Notice(
                title="Old Notice", type="circular", content="Expired", audience="students",
                start_at=datetime.now() - timedelta(days=20),
                end_at=datetime.now() - timedelta(days=10),
                status="active",
            ))
            db.commit()
        with Session(engine) as db:
            now = datetime.now()
            expired = db.query(Notice).filter(
                Notice.end_at < now
            ).all()
    finally:
        engine.dispose()
    assert len(expired) == 1
