"""Search and RAG endpoints."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_db, get_current_active_user
from app.models.user import User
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