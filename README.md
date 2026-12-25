# PolicyTime

A college policy management system with AI-powered search. Shows each student what applies to them and for how long.

## Features

- **College Structure Management**: Program > Branch > Sub-branch > Admission Year > Semester > Section hierarchy, fully configurable by admins without code changes
- **Role-Based Access Control**: Admin, Teacher/Staff, Student with enforced backend permissions
- **Notice Management**: Policies, rules, circulars, exams, events, updates with validity dates, audiences, and status tracking
- **Publishing Workflow**: Staff uploads → AI suggests type/audience/dates → Staff confirms → Preview → Publish
- **Student View**: Active, Upcoming, Deadlines, Archive tabs with filters, personal folders, tags, bookmarks
- **AI-Powered Search**: Semantic search with cross-encoder reranking, cited answers with notice/clause/page/validity citations
- **Applicability Check**: "Does this affect me?" with Applies/Does not apply/Needs checking reasoning
- **Change Tracking**: Full history with diffs, extensions, replacements, cancellations
- **Admin Dashboard**: Compare basic RAG vs PolicyTime on test questions

## Tech Stack

- **Backend**: Python, FastAPI, PostgreSQL + pgvector, PyMuPDF, BAAI/bge-small-en-v1.5, cross-encoder reranker, Gemini/Groq/Ollama, hashed passwords, pytest
- **Frontend**: React, TypeScript, Tailwind CSS, TanStack Query, React Router, React Hook Form, Zod
- **Deployment**: Docker Compose

## Quick Start

### Prerequisites

- Docker and Docker Compose
- At least one LLM API key (Gemini, Groq, or Ollama)

### Setup

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd PolicyTime
   ```

2. Copy environment file and configure:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

3. Start with Docker Compose:
   ```bash
   docker-compose up -d
   ```

4. Access the application:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Manual Development Setup

#### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
cp ../.env.example .env
# Edit .env
alembic upgrade head
uvicorn app.main:app --reload
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Project Structure

```
PolicyTime/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/    # API endpoints
│   │   ├── core/                # Config, security, dependencies, exceptions
│   │   ├── db/                  # Database session
│   │   ├── models/              # SQLAlchemy models
│   │   ├── schemas/             # Pydantic schemas
│   │   ├── services/            # Business logic
│   │   └── main.py              # FastAPI app
│   ├── alembic/                 # Database migrations
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/          # React components
│   │   ├── pages/               # Page components
│   │   ├── services/            # API client
│   │   ├── context/             # React context
│   │   ├── hooks/               # Custom hooks
│   │   ├── types/               # TypeScript types
│   │   └── utils/               # Utilities
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── .env.example
```

## College Structure

The hierarchy is: **Program > Branch > Sub-branch > Admission Year > Semester > Section**

- Programs may have no branches or sub-branches
- Selecting a parent includes all children
- Selecting one sub-branch excludes its siblings
- Admins can add/edit all levels without code changes

## Roles

| Role | Permissions |
|------|-------------|
| Admin | Manages structure/users, approves students, assigns staff, publishes to anyone |
| Teacher/Staff | Publishes only to assigned groups |
| Student | Selects own classes/semester (admin approves), sees only published items for them |

## Notice Fields

- **Type**: policy, rule, circular, exam, event, update
- **Audience**: "All students" or chosen groups (shown clearly)
- **Posted at**: Automatic
- **Valid from / Valid until**: Or "until replaced"
- **Action deadline**: If any
- **Status**: Scheduled, Active, Expired, Replaced, Cancelled
- **Timezone**: Asia/Kolkata (dates without time last until 11:59 PM)

## Publishing Flow

1. Staff uploads notice (PDF or manual)
2. System suggests type, audience, dates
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
- **Admin dashboard**: Basic RAG vs PolicyTime on 30+ test questions

## Testing

```bash
# Backend tests
cd backend
pytest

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