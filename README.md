# PolicyTime

Ask questions about college notices and get answers that cite the file and page they came from.

PolicyTime is a Retrieval-Augmented Generation (RAG) app. Admins publish typed or PDF notices to a whole college or to specific academic groups. Students search and ask questions, and only see what applies to them on the chosen date.

## How the RAG pipeline works

1. **Ingest:** text is extracted from the PDF page by page (PyMuPDF), split into overlapping chunks and embedded with `BAAI/bge-small-en-v1.5`.
2. **Store:** chunks, page numbers and vectors are saved in PostgreSQL with pgvector.
3. **Filter:** before any search, notices are limited by the user’s group, publication state, validity dates and cancelled/replaced status.
4. **Retrieve:** hybrid search combines vector similarity with PostgreSQL full-text search, merged by Reciprocal Rank Fusion.
5. **Rerank:** a cross-encoder (`ms-marco-MiniLM-L-6-v2`) orders the passages.
6. **Answer:** Gemini, Groq or Ollama answers from the top passages only, with numbered citations. The app shows each passage and can open the PDF at that page.

## Features

- PDF and typed notices with audience and validity dates
- Draft, publish, cancel, extend and replace
- College structure and academic groups
- Student profiles with admin approval
- Semantic search and question answering with citations
- Retrieval evaluation page: hit rate, top-1 rate and MRR, comparing hybrid with vector-only search

## Current limitations

- Scanned (image-only) PDFs are not supported.
- Teacher-to-group assignment has an API but no screen yet.
- There is no automated test suite yet.

## Tech stack

FastAPI, SQLAlchemy, PostgreSQL + pgvector, sentence-transformers, React, TypeScript, Tailwind CSS.

## Run locally

You need Python 3.12, Node.js 20 or later, and a PostgreSQL database with pgvector (a free Neon database works).

Backend (Windows PowerShell):

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create `backend/.env`:

```text
DATABASE_URL=postgresql+asyncpg://USER:PASSWORD@HOST/DBNAME?ssl=require
SECRET_KEY=a-long-random-string
GEMINI_API_KEY=
GROQ_API_KEY=
DEFAULT_LLM_PROVIDER=gemini
```

Then:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app
```

Frontend, in a second window:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:3000. API documentation is at http://localhost:8000/docs.

The first account registered is a student. To make it an admin, run this in your database:

```sql
update users set role='ADMIN' where email='you@example.com';
```
