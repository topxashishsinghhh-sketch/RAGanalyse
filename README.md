# PolicyTime

A college policy/notice system with role-based access and a RAG evaluation system (retrieval + generation quality, PDF extraction diagnostics).

## Overview

PolicyTime manages college notices and policies with role-based access (Admin/Teacher/Student/Parent) and a RAG evaluation system. It upgrades into a company-grade, resume-worthy project with a fully functional frontend.

## Key Features

- **Role-Based Access**: Admin (structure/users, approves students, assigns staff, publishes to anyone), Teacher (publish only to assigned groups), Student (sees only published items meant for them), Parent (sees notices for linked/approved children)
- **College Structure**: Program > Branch > Sub-branch > Admission Year > Semester > Section
- **Notice Management**: Type, audience, posted_at, valid_from/valid_until, action deadline, status; IST timezone; date without time lasts until 11:59 PM
- **RAG Evaluation**: Retrieval (vector/keyword/hybrid), BM25 lexical, dense embeddings, deterministic evidence reranker, configurable chunking, thresholds, date/access filters
- **PDF Extraction Diagnostics**: Quality assessment (good/partial/scanned/empty), OCR availability, publish eligibility, searchability scoring
- **Frontend**: React + TypeScript + Tailwind with reusable components, hero gradient cards, authenticated API

## Tech Stack

- **Backend**: Python, FastAPI, PostgreSQL + pgvector (dev SQLite), PyMuPDF, BAAI/bge-small-en-v1.5, reranker, Gemini/Groq/Ollama, hashed passwords, pytest, Docker Compose
- **Frontend**: React, TypeScript, Tailwind CSS
- **Deployment**: Docker Compose

## Quick Start

### Prerequisites

- Docker and Docker Compose (optional; dev uses local SQLite)
- Python 3.12+ (for backend)
- Node.js 20+ (for frontend)

### Setup

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd PolicyTime
   ```

2. Environment setup:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys (GEMINI_API_KEY / GROQ_API_KEY)
   ```

3. Backend:
   ```bash
   cd backend
   python -m venv venv
   source venv/Scripts/activate
   pip install -r requirements.txt
   alembic upgrade head
   uvicorn app.main:app --reload
   ```

4. Frontend:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

### Access

- Frontend: http://localhost:3000
- Backend API: http://127.0.0.1:8000
- API Docs: http://127.0.0.1:8000/docs

## Project Structure

```
PolicyTime/
├── backend/              # FastAPI backend
│   ├── app/              # Application code
│   │   ├── api/v1/endpoints/     # API endpoints
│   │   ├── core/               # Config, security, dependencies
│   │   ├── models/             # SQLAlchemy models
│   │   ├── schemas/            # Pydantic schemas
│   │   ├── services/           # Business logic
│   │   └── main.py             # FastAPI app
│   ├── alembic/            # Database migrations
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/             # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── pages/          # Page components
│   │   ├── services/       # API client
│   │   ├── context/        # React context
│   │   ├── types/          # TypeScript types
│   │   └── utils/          # Utilities
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml    # PostgreSQL + API + Web services
└── .env.example          # Environment variables
```

## Roles

| Role | Permissions |
|------|-------------|
| Admin | Manages structure/users, approves students, assigns staff, publishes to anyone |
| Teacher/Staff | Publishes only to assigned groups |
| Student | Sees only published items meant for them |
| Parent | Sees notices for linked/approved children |

## College Structure

Hierarchy: **Program > Branch > Sub-branch > Admission Year > Semester > Section**

- Programs may have no branches or sub-branches
- Selecting a parent includes all children
- Selecting one sub-branch excludes its siblings
- Admins can add/edit all levels without code changes

## Publishing Flow

1. Staff uploads notice (PDF or manual)
2. System suggests type, audience, dates (AI-assisted)
3. Staff **MUST confirm or correct** them, then preview and publish
4. Missing/unclear dates are **never guessed**
5. Staff can extend, replace, or cancel notices (history kept)

## Asking Flow

1. Read student's approved profile
2. Work out date in question (default: now)
3. Filter by audience and validity in database **BEFORE searching**
4. Search and rerank only those notices
5. Answer with notice, clause, page, and validity citations
6. AI never decides access; if evidence weak, says "not found"

## Student View Tabs

- **Active**: Currently valid notices
- **Upcoming**: Posted but not yet valid
- **Deadlines**: Notices with action deadlines
- **Archive**: Expired/replaced/cancelled notices

Filters: Type, "For all" vs "For my group", Date, Keyword
Personal: Folders, Tags, Bookmarks (never change official audience/dates)
Labels: "New" (≤3 days), "Ending soon" (≤7 days)

## Other Features

- **"Does this affect me?"**: Applies / Does not apply / Needs checking with reason
- **Timeline of changes**: Added/removed words diff
- **Change summaries**: Comparison between two dates
- **Conflict warnings**: For staff to review
- **Admin dashboard**: RAG evaluation on test questions

## Testing

```bash
# Backend tests
cd backend
python -m pytest -p no:asyncio -q

# Frontend tests
cd frontend
npm test
```

## Deployment

```bash
docker-compose -f docker-compose.yml up -d --build
```

## License

MIT