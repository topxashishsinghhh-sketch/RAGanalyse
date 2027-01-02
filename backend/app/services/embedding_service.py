"""Embedding service for vector search."""
from functools import lru_cache
from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from sentence_transformers import SentenceTransformer
import torch

from app.core.config import settings
from app.models.notice import Notice
from app.models.embedding import NoticeEmbedding
from app.services.pdf_service import PDFService


@lru_cache(maxsize=2)
def _load_model(name: str, device: str) -> SentenceTransformer:
    """Load once per process, not once per request."""
    return SentenceTransformer(name, device=device)


class EmbeddingService:
    """Service for generating and managing embeddings."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self._model: Optional[SentenceTransformer] = None
        self.pdf_service = PDFService()

    def _get_model(self) -> SentenceTransformer:
        """Get or load the embedding model."""
        if self._model is None:
            device = settings.EMBEDDING_DEVICE
            if device == "cuda" and not torch.cuda.is_available():
                device = "cpu"
            self._model = _load_model(settings.EMBEDDING_MODEL, device)
        return self._model

    async def generate_embeddings(self, notice_id: UUID) -> int:
        """Generate embeddings for a notice's content."""
        # Get notice
        result = await self.db.execute(select(Notice).where(Notice.id == notice_id))
        notice = result.scalar_one_or_none()
        if not notice:
            return 0

        # Delete existing embeddings
        await self.db.execute(delete(NoticeEmbedding).where(NoticeEmbedding.notice_id == notice_id))

        # Chunk the content
        chunks = self.pdf_service.extract_page_chunks(
            notice.content,
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
        )

        if not chunks:
            return 0

        # Generate embeddings
        model = self._get_model()
        texts = [chunk["text"] for chunk in chunks]
        embeddings = model.encode(texts, convert_to_tensor=False, show_progress_bar=False)

        # Save embeddings
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            notice_embedding = NoticeEmbedding(
                notice_id=notice_id,
                chunk_index=chunk["chunk_index"],
                chunk_text=chunk["text"],
                chunk_start_char=chunk["start_char"],
                chunk_end_char=chunk["end_char"],
                page_number=chunk["page_number"],
                embedding=embedding.tolist(),
                model_name=settings.EMBEDDING_MODEL,
            )
            self.db.add(notice_embedding)

        await self.db.commit()
        return len(chunks)

    async def get_embeddings(self, notice_id: UUID) -> List[NoticeEmbedding]:
        """Get all embeddings for a notice."""
        result = await self.db.execute(
            select(NoticeEmbedding)
            .where(NoticeEmbedding.notice_id == notice_id)
            .order_by(NoticeEmbedding.chunk_index)
        )
        return result.scalars().all()

    async def delete_embeddings(self, notice_id: UUID) -> int:
        """Delete all embeddings for a notice."""
        result = await self.db.execute(
            delete(NoticeEmbedding).where(NoticeEmbedding.notice_id == notice_id)
        )
        await self.db.commit()
        return result.rowcount