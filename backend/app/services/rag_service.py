"""RAG service for AI-powered question answering with citations."""
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

import google.generativeai as genai
from groq import Groq

from app.core.config import settings
from app.models.notice import Notice, NoticeType
from app.models.embedding import NoticeEmbedding
from app.services.search_service import SearchService
from app.schemas.notice import (
    NoticeSearchRequest,
    NoticeCitedAnswer,
    NoticeCitation,
)


class RAGService:
    """Service for RAG-based question answering."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.search_service = SearchService(db)
        self._init_llm_clients()

    def _init_llm_clients(self):
        """Initialize LLM clients."""
        self.gemini_model = None
        self.groq_client = None
        self.ollama_client = None

        if settings.GEMINI_API_KEY:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self.gemini_model = genai.GenerativeModel("gemini-1.5-flash")

        if settings.GROQ_API_KEY:
            self.groq_client = Groq(api_key=settings.GROQ_API_KEY)

        # Ollama doesn't need a client init, uses HTTP

    async def answer_question(
        self,
        request: NoticeSearchRequest,
        current_user_id: UUID,
    ) -> NoticeCitedAnswer:
        """
        Answer a question using RAG.
        Flow:
        1. Read student's approved profile (if student)
        2. Work out the date in the question (default: now)
        3. Filter by audience and validity in database BEFORE searching
        4. Search and rerank only those notices
        5. Answer with notice, clause, page and validity citations
        """
        # Get current user
        from app.models.user import User
        result = await self.db.execute(select(User).where(User.id == current_user_id))
        current_user = result.scalar_one_or_none()
        if not current_user:
            raise ValueError("User not found")

        # Determine query date
        query_date = request.date or datetime.now(timezone.utc)

        # Search for relevant notices (already filtered by audience and validity)
        search_results, total = await self.search_service.search_notices(
            query=request.query,
            current_user=current_user,
            type=request.type,
            date=query_date,
            include_expired=request.include_expired,
            page=request.page,
            page_size=request.page_size,
        )

        if not search_results:
            return NoticeCitedAnswer(
                answer="Not found. No relevant notices match your query for the specified date and audience.",
                citations=[],
                confidence=0.0,
                query_date=query_date,
                filters_applied={
                    "type": request.type.value if request.type else None,
                    "date": query_date.isoformat(),
                    "include_expired": request.include_expired,
                },
                not_found=True,
            )

        # Build context from search results
        context_parts = []
        citations = []

        for result in search_results:
            notice = result.notice
            for i, chunk in enumerate(result.matched_chunks):
                context_parts.append(f"[Notice: {notice.title} (Type: {notice.type.value}, Valid: {notice.valid_from.date()} to {(notice.valid_until or 'until replaced').date() if notice.valid_until else 'until replaced'})]\n{chunk}")

                citations.append(NoticeCitation(
                    notice_id=notice.id,
                    notice_title=notice.title,
                    notice_type=notice.type,
                    clause=chunk[:200] + "..." if len(chunk) > 200 else chunk,
                    page_number=None,  # Would need chunk-level page tracking
                    chunk_index=i,
                    valid_from=notice.valid_from,
                    valid_until=notice.valid_until,
                    relevance_score=result.relevance_score,
                ))

        context = "\n\n---\n\n".join(context_parts)

        # Generate answer using LLM
        answer, confidence = await self._generate_answer(request.query, context, query_date)

        return NoticeCitedAnswer(
            answer=answer,
            citations=citations[:10],  # Limit citations
            confidence=confidence,
            query_date=query_date,
            filters_applied={
                "type": request.type.value if request.type else None,
                "date": query_date.isoformat(),
                "include_expired": request.include_expired,
            },
            not_found=False,
        )

    async def _generate_answer(
        self,
        query: str,
        context: str,
        query_date: datetime,
    ) -> tuple[str, float]:
        """Generate answer using LLM."""
        system_prompt = f"""You are PolicyTime, an AI assistant for college policies and notices.
Answer the student's question based ONLY on the provided notices.
Current date for validity checking: {query_date.date()}

Rules:
1. Only use information from the provided notices
2. Cite specific notices, clauses, and validity periods
3. If a notice is not valid on the query date, mention it
4. If information is insufficient, say "Not found"
5. Be concise and clear
6. Use simple language

Context:
{context}

Question: {query}

Answer:"""

        # Try providers in order
        for provider in [settings.DEFAULT_LLM_PROVIDER, "gemini", "groq", "ollama"]:
            try:
                if provider == "gemini" and self.gemini_model:
                    response = self.gemini_model.generate_content(system_prompt)
                    return response.text.strip(), 0.8
                elif provider == "groq" and self.groq_client:
                    response = self.groq_client.chat.completions.create(
                        model="llama-3.1-8b-instant",
                        messages=[{"role": "user", "content": system_prompt}],
                        temperature=0.1,
                        max_tokens=1000,
                    )
                    return response.choices[0].message.content.strip(), 0.8
                elif provider == "ollama":
                    import httpx
                    async with httpx.AsyncClient(timeout=60.0) as client:
                        response = await client.post(
                            f"{settings.OLLAMA_BASE_URL}/api/generate",
                            json={
                                "model": settings.OLLAMA_MODEL,
                                "prompt": system_prompt,
                                "stream": False,
                                "options": {"temperature": 0.1},
                            },
                        )
                        if response.status_code == 200:
                            return response.json()["response"].strip(), 0.7
            except Exception as e:
                continue

        # Fallback
        return "Unable to generate answer. Please check LLM configuration.", 0.0

    async def check_applicability(
        self,
        notice_id: UUID,
        current_user_id: UUID,
    ) -> Dict[str, Any]:
        """Check if a notice applies to a student."""
        from app.models.user import User
        result = await self.db.execute(select(User).where(User.id == current_user_id))
        current_user = result.scalar_one_or_none()
        if not current_user:
            raise ValueError("User not found")

        # Get notice
        result = await self.db.execute(select(Notice).where(Notice.id == notice_id))
        notice = result.scalar_one_or_none()
        if not notice:
            raise ValueError("Notice not found")

        # Check audience
        applies = False
        reason = ""

        if notice.is_for_all_students:
            applies = True
            reason = "Notice is for all students"
        else:
            # Check if user's academic group is in audiences
            from app.models.student_profile import StudentProfile, ProfileStatus
            result = await self.db.execute(
                select(StudentProfile.academic_group_id).where(
                    StudentProfile.user_id == current_user_id,
                    StudentProfile.status == ProfileStatus.APPROVED,
                )
            )
            student_group = result.scalar_one_or_none()

            if student_group:
                from app.models.notice import NoticeAudience
                result = await self.db.execute(
                    select(NoticeAudience).where(
                        NoticeAudience.notice_id == notice_id,
                        NoticeAudience.academic_group_id == student_group,
                    )
                )
                audience = result.scalar_one_or_none()
                if audience:
                    applies = True
                    reason = f"Notice targets your group: {audience.academic_group.name}"
                else:
                    reason = "Notice does not target your academic group"
            else:
                reason = "You don't have an approved academic profile"

        # Check validity
        now = datetime.now(timezone.utc)
        if applies:
            if notice.cancelled_at:
                applies = False
                reason = "Notice has been cancelled"
            elif now < notice.valid_from:
                reason += f" (Upcoming: valid from {notice.valid_from.date()})"
            elif notice.valid_until and now > notice.valid_until and not notice.is_until_replaced:
                applies = False
                reason = f"Notice expired on {notice.valid_until.date()}"
            elif notice.is_until_replaced:
                reason += " (Valid until replaced)"
            else:
                reason += f" (Currently valid until {notice.valid_until.date() if notice.valid_until else 'until replaced'})"

        return {
            "applies": applies,
            "reason": reason,
            "notice": {
                "id": notice.id,
                "title": notice.title,
                "type": notice.type.value,
                "valid_from": notice.valid_from.isoformat(),
                "valid_until": notice.valid_until.isoformat() if notice.valid_until else None,
                "is_until_replaced": notice.is_until_replaced,
                "status": notice.status.value,
            },
        }