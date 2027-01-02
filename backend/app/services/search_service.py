"""Search service for semantic and keyword search."""
import math
import re
from datetime import datetime, timezone
from functools import lru_cache
from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, text
from sqlalchemy.orm import selectinload
from pgvector.sqlalchemy import Vector

from sentence_transformers import CrossEncoder
import torch

from app.core.config import settings
from app.models.notice import Notice, NoticeType, NoticeStatus, NoticeAudience
from app.models.embedding import NoticeEmbedding
from app.models.college_structure import AcademicGroup
from app.models.user import User, Role
from app.schemas.notice import NoticeSearchResult, NoticeResponse


@lru_cache(maxsize=2)
def _load_cross_encoder(name: str, device: str) -> CrossEncoder:
    return CrossEncoder(name, device=device)


class SearchService:
    """Service for searching notices with vector similarity and filters."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self._cross_encoder: Optional[CrossEncoder] = None
        self.hybrid = settings.HYBRID_SEARCH
        self.stats = {"searchable_notices": 0, "chunks_retrieved": 0}

    def _get_cross_encoder(self) -> CrossEncoder:
        """Get or load the cross-encoder for reranking."""
        if self._cross_encoder is None:
            device = settings.EMBEDDING_DEVICE
            if device == "cuda" and not torch.cuda.is_available():
                device = "cpu"
            self._cross_encoder = _load_cross_encoder(settings.CROSS_ENCODER_MODEL, device)
        return self._cross_encoder

    async def search_notices(
        self,
        query: str,
        current_user: User,
        type: Optional[NoticeType] = None,
        date: Optional[datetime] = None,
        include_expired: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[NoticeSearchResult], int]:
        """
        Search notices with vector similarity.
        Steps:
        1. Get user's accessible notice IDs based on role and date
        2. Vector search on embeddings
        3. Rerank with cross-encoder
        4. Return paginated results
        """
        # Determine query date (default: now)
        query_date = date or datetime.now(timezone.utc)

        # Get accessible notice IDs
        accessible_notice_ids = await self._get_accessible_notice_ids(current_user, query_date, include_expired)

        self.stats["searchable_notices"] = len(accessible_notice_ids)
        if not accessible_notice_ids:
            return [], 0

        # Generate query embedding
        from app.services.embedding_service import EmbeddingService
        embedding_service = EmbeddingService(self.db)
        model = embedding_service._get_model()
        query_embedding = model.encode([query], convert_to_tensor=False)[0]

        # Vector similarity search
        # Use pgvector's cosine similarity
        similarity_threshold = settings.SIMILARITY_THRESHOLD

        # Build the vector search query
        vector_query = (
            select(
                NoticeEmbedding.notice_id,
                NoticeEmbedding.chunk_index,
                NoticeEmbedding.chunk_text,
                NoticeEmbedding.page_number,
                (1 - NoticeEmbedding.embedding.cosine_distance(query_embedding)).label("similarity"),
            )
            .where(
                NoticeEmbedding.notice_id.in_(accessible_notice_ids),
                (1 - NoticeEmbedding.embedding.cosine_distance(query_embedding)) >= similarity_threshold,
            )
            .order_by(text("similarity DESC"))
            .limit(settings.TOP_K_RETRIEVAL)
        )

        result = await self.db.execute(vector_query)
        raw_results = result.all()

        if self.hybrid:
            raw_results = await self._fuse_with_keywords(query, query_embedding, accessible_notice_ids, raw_results)
        self.stats["chunks_retrieved"] = len(raw_results)
        if not raw_results:
            return [], 0

        # Group by notice_id and get top chunks per notice
        notice_chunks = {}
        for row in raw_results:
            nid = row.notice_id
            if nid not in notice_chunks:
                notice_chunks[nid] = []
            notice_chunks[nid].append({
                "chunk_index": row.chunk_index,
                "text": row.chunk_text,
                "page_number": row.page_number,
                "similarity": float(row.similarity),
            })

        # Get notice details for retrieved notices
        notice_ids = list(notice_chunks.keys())
        notices_result = await self.db.execute(
            select(Notice)
            .options(selectinload(Notice.audiences).selectinload(NoticeAudience.academic_group))
            .where(Notice.id.in_(notice_ids))
        )
        notices = {n.id: n for n in notices_result.scalars().all()}

        # Apply type filter if specified
        if type:
            notice_ids = [nid for nid in notice_ids if notices[nid].type == type]
            notice_chunks = {k: v for k, v in notice_chunks.items() if k in notice_ids}

        # Rerank with cross-encoder
        reranked = await self._rerank_results(query, notice_chunks, notices)

        # Paginate
        total = len(reranked)
        start = (page - 1) * page_size
        end = start + page_size
        paginated = reranked[start:end]

        # Convert to response
        results = []
        for item in paginated:
            notice = notices[item["notice_id"]]
            results.append(NoticeSearchResult(
                notice=NoticeResponse.model_validate(notice),
                relevance_score=item["rerank_score"],
                matched_chunks=[c["text"] for c in item["chunks"][:3]],
                sources=item["chunks"][:3],
            ))

        return results, total

    async def _fuse_with_keywords(self, query: str, query_embedding, notice_ids, vector_rows) -> list:
        """Add keyword matches (PostgreSQL full-text) and merge both lists by Reciprocal Rank Fusion."""
        words = re.findall(r"\w+", query)
        if not words:
            return list(vector_rows)
        document = func.to_tsvector("english", NoticeEmbedding.chunk_text)
        tsquery = func.to_tsquery("english", " | ".join(words))  # any word may match
        keyword_rows = (await self.db.execute(
            select(
                NoticeEmbedding.notice_id,
                NoticeEmbedding.chunk_index,
                NoticeEmbedding.chunk_text,
                NoticeEmbedding.page_number,
                (1 - NoticeEmbedding.embedding.cosine_distance(query_embedding)).label("similarity"),
            )
            .where(NoticeEmbedding.notice_id.in_(notice_ids), document.op("@@")(tsquery))
            .order_by(func.ts_rank_cd(document, tsquery).desc())
            .limit(settings.TOP_K_RETRIEVAL)
        )).all()
        self.stats["keyword_matches"] = len(keyword_rows)

        scores, rows = {}, {}
        for ranking in (vector_rows, keyword_rows):
            for rank, row in enumerate(ranking, start=1):
                key = (row.notice_id, row.chunk_index)
                rows[key] = row
                scores[key] = scores.get(key, 0.0) + 1 / (60 + rank)
        best = sorted(scores, key=scores.get, reverse=True)[:settings.TOP_K_RETRIEVAL]
        return [rows[k] for k in best]

    async def _get_accessible_notice_ids(
        self,
        current_user: User,
        query_date: datetime,
        include_expired: bool,
    ) -> List[UUID]:
        """Get notice IDs accessible to the user at the given date."""
        if current_user.role == Role.ADMIN:
            # Admin sees all
            query = select(Notice.id).where(Notice.published_at.isnot(None))
        elif current_user.role == Role.TEACHER:
            # Staff sees notices for their assigned groups + all-student notices
            from app.models.staff_assignment import StaffAssignment
            result = await self.db.execute(
                select(StaffAssignment.academic_group_id).where(
                    StaffAssignment.staff_id == current_user.id,
                    StaffAssignment.is_active == True,
                )
            )
            assigned_groups = {row[0] for row in result.all()}

            if not assigned_groups:
                # Only all-student notices
                query = select(Notice.id).where(
                    Notice.published_at.isnot(None),
                    Notice.is_for_all_students == True,
                )
            else:
                query = select(Notice.id).where(
                    Notice.published_at.isnot(None),
                    or_(
                        Notice.is_for_all_students == True,
                        Notice.id.in_(
                            select(NoticeAudience.notice_id).where(
                                NoticeAudience.academic_group_id.in_(assigned_groups)
                            )
                        ),
                    ),
                )
        else:
            # Student sees published notices for their approved group
            from app.models.student_profile import StudentProfile, ProfileStatus
            result = await self.db.execute(
                select(StudentProfile.academic_group_id).where(
                    StudentProfile.user_id == current_user.id,
                    StudentProfile.status == ProfileStatus.APPROVED,
                )
            )
            student_group = result.scalar_one_or_none()
            if not student_group:
                return []

            query = select(Notice.id).where(
                Notice.published_at.isnot(None),
                or_(
                    Notice.is_for_all_students == True,
                    Notice.id.in_(
                        select(NoticeAudience.notice_id).where(
                            NoticeAudience.academic_group_id == student_group
                        )
                    ),
                ),
            )

        # Apply date filtering: notice must be posted and valid at query_date
        query = query.where(
            Notice.posted_at <= query_date,
            or_(
                Notice.valid_from <= query_date,
                Notice.valid_from.is_(None),
            ),
        )

        if not include_expired:
            query = query.where(
                or_(
                    Notice.valid_until.is_(None),
                    Notice.valid_until >= query_date,
                    Notice.is_until_replaced == True,
                )
            )
        # Exclude cancelled and replaced notices unless explicitly including expired
        query = query.where(
            Notice.status.notin_([NoticeStatus.CANCELLED, NoticeStatus.REPLACED])
        )

        result = await self.db.execute(query)
        return [row[0] for row in result.all()]

    async def _rerank_results(
        self,
        query: str,
        notice_chunks: dict,
        notices: dict,
    ) -> List[dict]:
        """Rerank results using cross-encoder."""
        flat = [(nid, c) for nid, chunks in notice_chunks.items() for c in chunks]
        if not flat:
            return []
        scores = self._get_cross_encoder().predict([[query, c["text"]] for _, c in flat], show_progress_bar=False)

        grouped: dict = {}
        for (nid, chunk), score in zip(flat, scores):
            # The cross-encoder returns an unbounded logit; squash it to 0..1
            chunk["rerank_score"] = 1 / (1 + math.exp(-float(score)))
            grouped.setdefault(nid, []).append(chunk)

        reranked = []
        for nid, chunks in grouped.items():
            chunks.sort(key=lambda c: c["rerank_score"], reverse=True)
            reranked.append({"notice_id": nid, "rerank_score": chunks[0]["rerank_score"], "chunks": chunks})
        reranked.sort(key=lambda x: x["rerank_score"], reverse=True)
        return reranked[:settings.TOP_K_RERANK]
