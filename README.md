# PolicyTime

A college notice and communication system. Students, parents and teachers see
only the notices targeted at them; admins and assigned teachers publish. Built
with FastAPI, SQLite (FTS5) and a React + TypeScript frontend, running locally
on Windows with no Docker or cloud services.

## Status: Phases 1-4 complete

- **Phase 1** - database foundation, SQLite schema, FTS5, sample data
- **Phase 2** - JWT login, roles, admin CRUD for the college structure and users
- **Phase 3** - notice publishing, audience/target isolation, PDF upload/download,
  versioning, withdrawal, recipient previews
- **Phase 4** - frontend wired to the Phase 3 API: dashboards, notice creation
  with preview/publish, admin user and structure management, profile/password

## Quick Start (Windows, local - no Docker)

### Prerequisites

- Python 3.14 with pip
- Node.js 18+ and npm (the frontend uses Vite)
- The project's Python environment (dependencies already installed in this
  workspace; otherwise install them once)

### Backend

```powershell
cd backend
pip install -r requirements.txt      # once
python seed_sample_data.py           # create/reload labelled sample data
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for API docs, or
http://127.0.0.1:8000/api/v1/health for a health check.

### Frontend

In a second terminal:

```powershell
cd frontend
npm install                          # once
npm run dev                          # http://localhost:3000
```

The dev server proxies `/api/*` to the backend on port 8000. For a production
build, run `npm run build` and serve the generated `dist/` folder.

### Sample logins (clearly labelled SAMPLE DATA)

| Role | Email | Password | Notes |
|------|-------|----------|-------|
| Admin | admin@college.edu | Admin123! | |
| Teacher | teacher@college.edu | Teacher123! | assigned to Section A |
| Student | student.a@college.edu | Student123! | BTech IT, Section A |
| Student | student.b@college.edu | Student123! | BTech IT, Section B |
| Parent | parent@college.edu | Parent123! | linked to student.a |

`seed_sample_data.py` cleans previous sample data first, so it is safe to re-run.
For an empty database, delete `policytime.db` and run the seed again.

## What is implemented

### College structure

The hierarchy is:

**Course > Specialization > Sub-specialization > Admission Batch > Year >
Semester > Section**, plus **Subject Groups** and **Subjects** (with optional
group membership).

Admins can create, update and delete every level through the API and the
frontend. Foreign keys are enforced in SQLite, so deleting a parent removes its
children according to the schema. Selecting a parent includes all children;
selecting a sub-specialization excludes its siblings.

### Roles and access

| Role | Permissions |
|------|-------------|
| Admin | Manage users/structure, publish/withdraw/edit any notice, reset passwords |
| Teacher | Publish to their assigned course/specialization/section; edit/withdraw their own notices |
| Student | See only notices matching the audience and the approved student profile |
| Parent | See only notices for approved, linked children |

Access is enforced on the backend before any list/detail/file response, so
invisible notices return 404 rather than being filtered in the UI.

### Notices

- Types: policy, rule, circular, exam, event, update, news
- Audience: `students`, `parents`, `teachers`, `all`, or comma-separated mixes
  (e.g. `students,parents`)
- Target: optional `target_level` (college, course, specialization,
  sub-specialization, admission_batch, year, semester, section, subject) and
  integer `target_id`
- Timing: `start_at`, `end_at`, optional action `deadline`, all in IST
  (Asia/Kolkata); naive dates are interpreted in IST
- Status: draft/scheduled/active/expired/archived/replaced/cancelled, computed
  from the dates
- PDF upload: PyMuPDF extracts text and stores the file; the file endpoint
  enforces the same audience/target rules
- Update creates a new version and keeps the old one; withdraw cancels the
  notice while keeping versions
- `/notices/preview` returns recipient counts and samples without saving

The frontend provides a notice list with type/status/keyword filters, a detail
view with PDF download, a create page with recipient preview and text/PDF
publish, and a staff view with withdraw actions. Admins can manage users and
the full college structure from the UI.

## API (base http://127.0.0.1:8000/api/v1)

| Method | Path | Who | What |
|-------|------|-----|------|
| POST | /auth/login | public | form `username`=email + password -> JWT + user |
| GET | /auth/me | logged-in | current user |
| POST | /auth/change-password | logged-in | change own password |
| GET | /users | Admin | list users |
| POST | /users | Admin | create user |
| GET/PATCH/DELETE | /users/{id} | Admin | get/update/delete (cannot delete self) |
| POST | /users/{id}/reset-password | Admin | reset a user's password |
| GET | /college-structure/{courses,specializations,sub-specializations,admission-batches,years,semesters,sections,subject-groups,subjects} | any logged-in | list |
| POST/PATCH/DELETE | /college-structure/.../{id} | Admin | create/update/delete |
| POST | /notices/preview | logged-in | preview recipients + computed status (no save) |
| POST | /notices | Admin/assigned teacher | create + publish (JSON) |
| POST | /notices/upload | Admin/assigned teacher | create + publish from PDF (multipart) |
| GET | /notices?include_upcoming=true | logged-in | notices the current user can see |
| GET | /notices/{id} | viewer/author | get one (404 if not visible) |
| PATCH | /notices/{id} | author/Admin | new version, old kept |
| POST | /notices/{id}/publish | author/Admin | publish a draft |
| POST | /notices/{id}/withdraw | author/Admin | cancel (old versions kept) |
| GET | /notices/{id}/file | viewer/author | download the PDF (404 if not allowed) |

Login is a form POST (`username`=email, `password`). The first 5 failed logins
for an email are locked for 5 minutes (in-memory; resets on restart).

## Frontend routes

| Route | Roles | Page |
|-------|-------|------|
| /login | public | sign in |
| /dashboard | student | notice list with filters |
| /staff/dashboard | teacher/admin | my notices, withdraw |
| /admin/dashboard | admin | counts and recent notices |
| /admin/users | admin | create/edit/delete users, reset passwords |
| /admin/structure | admin | CRUD for all structure entities |
| /notices/create | teacher/admin | preview + publish text/PDF |
| /notices/:id | viewer/author | detail, PDF download, new version, publish/withdraw |
| /profile | all | account details and password change |

## Testing

Backend (28 tests, all passing):

```powershell
cd backend
python -m pytest -p no:asyncio -q
```

The `-p no:asyncio` flag disables the asyncio plugin, which is incompatible
with the installed pytest on Python 3.14; the tests are synchronous.

Frontend production build (TypeScript + Vite):

```powershell
cd frontend
npm run build
```

An end-to-end browser check (admin login, users, structure, notice preview/
publish/detail, and a student seeing the published notice) was run successfully
during development. Temporary Playwright scripts are not committed.

## Notes

- Python 3.14: bcrypt is used directly (passlib has a 72-byte/3.14 bug);
  SQLAlchemy 2.1.10, Pydantic v2, pydantic-settings and FastAPI are used.
  Models avoid `Optional` inside `Mapped[...]` (use `nullable=True`).
- The backend is synchronous SQLAlchemy; `get_db` is a sync dependency.
- Login rate limiting is in-memory. Production hardening (persistent locks,
  secure cookies) is future work.
- AI search/RAG, folders, tags, bookmarks, student-profile approval and
  staff-assignment screens from the earlier scaffold are not part of the
  current backend/frontend; they were replaced by the Phase 3 notice model.
- `requirements.txt` pins may differ from the installed environment (e.g.
  FastAPI/pytest versions); reconcile them if exact reproducibility is required.
- Runs locally on Windows: no Docker, no cloud, no LLM API key required for the
  notice features.

## License

MIT