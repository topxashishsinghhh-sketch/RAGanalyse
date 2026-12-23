"""Tests for Phase 2: login, roles, college structure, password reset.

Uses a throwaway SQLite file and overrides the get_db dependency so the API
is tested against an isolated database.
"""
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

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
    SubSpecialization,
    Year,
)
from app.models.user import User

TEST_DB = "./test_api.db"


def build_engine():
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    engine = create_engine(f"sqlite:///{TEST_DB}")
    enable_fk(engine)
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def client():
    engine = build_engine()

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

    # Seed two users: an admin and a student.
    with Session(engine) as db:
        db.add_all([
            User(email="admin@test.com", hashed_password=hash_password("Admin123!"),
                 full_name="Admin", role="admin", is_verified=True),
            User(email="student@test.com", hashed_password=hash_password("Student123!"),
                 full_name="Student", role="student", is_verified=True),
        ])
        db.commit()

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
    engine.dispose()
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)


def headers(client, email, password):
    r = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_login_success(client):
    r = client.post("/api/v1/auth/login", data={"username": "admin@test.com", "password": "Admin123!"})
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["role"] == "admin"
    assert body["user"]["email"] == "admin@test.com"


def test_login_wrong_password_401(client):
    r = client.post("/api/v1/auth/login", data={"username": "admin@test.com", "password": "wrong"})
    assert r.status_code == 401


def test_me_requires_token(client):
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 401


def test_me_returns_current_user(client):
    h = headers(client, "student@test.com", "Student123!")
    r = client.get("/api/v1/auth/me", headers=h)
    assert r.status_code == 200
    assert r.json()["email"] == "student@test.com"


def test_student_cannot_create_course(client):
    h = headers(client, "student@test.com", "Student123!")
    r = client.post("/api/v1/college-structure/courses", headers=h,
                    json={"name": "BTech", "code": "BTECH"})
    assert r.status_code == 403


def test_admin_can_create_and_read_course(client):
    h = headers(client, "admin@test.com", "Admin123!")
    r = client.post("/api/v1/college-structure/courses", headers=h,
                    json={"name": "Bachelor of Technology", "code": "BTECH"})
    assert r.status_code == 201, r.text
    course_id = r.json()["id"]
    r2 = client.get(f"/api/v1/college-structure/courses/{course_id}", headers=h)
    assert r2.status_code == 200
    assert r2.json()["code"] == "BTECH"


def test_student_can_read_structure(client):
    h = headers(client, "student@test.com", "Student123!")
    r = client.get("/api/v1/college-structure/courses", headers=h)
    assert r.status_code == 200


def test_bad_parent_id_returns_400(client):
    h = headers(client, "admin@test.com", "Admin123!")
    r = client.post("/api/v1/college-structure/specializations", headers=h,
                    json={"course_id": 99999, "name": "IT", "code": "IT"})
    assert r.status_code == 400


def test_full_hierarchy_creation(client):
    h = headers(client, "admin@test.com", "Admin123!")
    course = client.post("/api/v1/college-structure/courses", headers=h,
                        json={"name": "BTech", "code": "BTECH"}).json()
    spec = client.post("/api/v1/college-structure/specializations", headers=h,
                    json={"course_id": course["id"], "name": "IT", "code": "IT"}).json()
    sub = client.post("/api/v1/college-structure/sub-specializations", headers=h,
                    json={"specialization_id": spec["id"], "name": "General", "code": "GEN"}).json()
    batch = client.post("/api/v1/college-structure/admission-batches", headers=h,
                    json={"sub_specialization_id": sub["id"], "name": "2024 Batch", "year": 2024}).json()
    year = client.post("/api/v1/college-structure/years", headers=h,
                    json={"admission_batch_id": batch["id"], "name": "1st Year"}).json()
    sem = client.post("/api/v1/college-structure/semesters", headers=h,
                    json={"year_id": year["id"], "name": "Semester 1"}).json()
    sec = client.post("/api/v1/college-structure/sections", headers=h,
                    json={"semester_id": sem["id"], "name": "Section A"}).json()
    assert all([course["id"], spec["id"], sub["id"], batch["id"], year["id"], sem["id"], sec["id"]])

    # Update a section and verify persistence
    patched = client.patch(f"/api/v1/college-structure/sections/{sec['id']}", headers=h,
                          json={"name": "Section A1"}).json()
    assert patched["name"] == "Section A1"

    # Delete the section and verify it is gone
    delr = client.delete(f"/api/v1/college-structure/sections/{sec['id']}", headers=h)
    assert delr.status_code == 204
    assert client.get(f"/api/v1/college-structure/sections/{sec['id']}", headers=h).status_code == 404


def test_admin_can_reset_password(client):
    h = headers(client, "admin@test.com", "Admin123!")
    user = client.get("/api/v1/users/", headers=h).json()
    student = next(u for u in user if u["email"] == "student@test.com")
    r = client.post(f"/api/v1/users/{student['id']}/reset-password",
                    headers=h, json={"new_password": "NewPass123!"})
    assert r.status_code == 200

    # Old password fails, new password works
    old = client.post("/api/v1/auth/login", data={"username": "student@test.com", "password": "Student123!"})
    assert old.status_code == 401
    new = client.post("/api/v1/auth/login", data={"username": "student@test.com", "password": "NewPass123!"})
    assert new.status_code == 200


def test_admin_cannot_delete_self(client):
    h = headers(client, "admin@test.com", "Admin123!")
    me = client.get("/api/v1/auth/me", headers=h).json()
    r = client.delete(f"/api/v1/users/{me['id']}", headers=h)
    assert r.status_code == 400


def test_non_admin_cannot_list_users(client):
    h = headers(client, "student@test.com", "Student123!")
    r = client.get("/api/v1/users/", headers=h)
    assert r.status_code == 403
