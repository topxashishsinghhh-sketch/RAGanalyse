"""Search and RAG endpoints."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, get_current_active_user
from app.core.config import settings
from app.models.user import User, Role
from app.schemas.notice import (
    NoticeSearchRequest,
    NoticeSearchResult,
    NoticeCitedAnswer,
)
from app.schemas.common import PaginatedResponse
from app.services.search_service import SearchService
from app.services.rag_service import RAGService

router = APIRouter()


@router.post("", response_model=PaginatedResponse[NoticeSearchResult])
async def search_notices(
    request: NoticeSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    search_service: SearchService = Depends(lambda db=Depends(get_db): SearchService(db)),
):
    """Search notices with semantic similarity."""
    results, total = await search_service.search_notices(
        query=request.query,
        current_user=current_user,
        type=request.type,
        date=request.date,
        include_expired=request.include_expired,
        page=request.page,
        page_size=request.page_size,
    )

    total_pages = (total + request.page_size - 1) // request.page_size

    return PaginatedResponse(
        items=results,
        total=total,
        page=request.page,
        page_size=request.page_size,
        total_pages=total_pages,
        has_next=request.page < total_pages,
        has_prev=request.page > 1,
    )


@router.post("/ask", response_model=NoticeCitedAnswer)
async def ask_question(
    request: NoticeSearchRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    rag_service: RAGService = Depends(lambda db=Depends(get_db): RAGService(db)),
):
    """Ask a question and get a cited answer (RAG)."""
    return await rag_service.answer_question(request, current_user.id)


@router.get("/check/{notice_id}")
async def check_applicability(
    notice_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    rag_service: RAGService = Depends(lambda db=Depends(get_db): RAGService(db)),
):
    """Check if a notice applies to the current student."""
    if current_user.role != "student":
        raise HTTPException(status_code=403, detail="Only students can check applicability")

    return await rag_service.check_applicability(notice_id, current_user.id)

class EvalCase(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    expected_title: str = ""
    expected_page: int | None = Field(None, ge=1)


class EvalRequest(BaseModel):
    cases: list[EvalCase] = Field(min_length=1, max_length=20)


@router.post("/evaluate")
async def evaluate_retrieval(
    request: EvalRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Admin only. Measure retrieval: is the expected notice/page among the passages the AI would get?"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="Admin only")
    if any(not c.expected_title.strip() and c.expected_page is None for c in request.cases):
        raise HTTPException(status_code=422, detail="Each case needs an expected title or page")
    service = SearchService(db)

    async def run(hybrid: bool) -> dict:
        service.hybrid = hybrid
        rows = []
        for case in request.cases:
            results, _ = await service.search_notices(query=case.question, current_user=current_user, page_size=20)
            passages = sorted(
                ((r.notice.title, c) for r in results for c in r.sources),
                key=lambda p: p[1].rerank_score, reverse=True,
            )[:settings.TOP_K_RERANK]
            rank = next((
                i for i, (title, c) in enumerate(passages, start=1)
                if case.expected_title.strip().lower() in title.lower()
                and (case.expected_page is None or c.page_number == case.expected_page)
            ), None)
            top = passages[0] if passages else None
            rows.append({
                "question": case.question,
                "rank": rank,
                "top_title": top[0] if top else None,
                "top_page": top[1].page_number if top else None,
            })
        return {
            "total": len(rows),
            "k": settings.TOP_K_RERANK,
            "hit_rate": sum(r["rank"] is not None for r in rows) / len(rows),
            "top1_rate": sum(r["rank"] == 1 for r in rows) / len(rows),
            "mrr": sum(1 / r["rank"] for r in rows if r["rank"]) / len(rows),
            "results": rows,
        }

    return {**await run(True), "vector_only": await run(False)}
