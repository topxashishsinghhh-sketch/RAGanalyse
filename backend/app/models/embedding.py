"""Embedding model for vector search with pgvector."""

from datetime import datetime

from typing import Optional

from uuid import uuid4



from sqlalchemy import (
    String,
    Text,
    Integer,
    DateTime,
    ForeignKey,
    Index,
    UniqueConstraint,
    func,
)

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.dialects.postgresql import UUID
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import Mapped, mapped_column, relationship



from app.db.session import Base

from app.core.config import settings





class NoticeEmbedding(Base):

    """Vector embeddings for notice chunks for semantic search."""

    __tablename__ = "notice_embeddings"



    id: Mapped[UUID] = mapped_column(

        UUID(as_uuid=True),

        primary_key=True,

        default=uuid4,

    )

    notice_id: Mapped[UUID] = mapped_column(

        UUID(as_uuid=True),

        ForeignKey("notices.id", ondelete="CASCADE"),

        nullable=False,

        index=True,

    )

    chunk_index: Mapped[int] = mapped_column(

        Integer,

        nullable=False,

    )

    chunk_text: Mapped[str] = mapped_column(

        Text,

        nullable=False,

    )

    chunk_start_char: Mapped[int] = mapped_column(

        Integer,

        nullable=False,

    )

    chunk_end_char: Mapped[int] = mapped_column(

        Integer,

        nullable=False,

    )

    page_number: Mapped[Optional[int]] = mapped_column(

        Integer,

        nullable=True,

    )

    embedding: Mapped[list[float]] = mapped_column(

        Vector(settings.EMBEDDING_DIMENSION),

        nullable=False,

    )

    model_name: Mapped[str] = mapped_column(

        String(255),

        nullable=False,

        default=settings.EMBEDDING_MODEL,

    )

    created_at: Mapped[datetime] = mapped_column(

        DateTime(timezone=True),

        server_default=func.now(),

        nullable=False,

    )



    # Relationships

    notice: Mapped["Notice"] = relationship(

        "Notice",

        back_populates="embeddings",

    )



    __table_args__ = (

        UniqueConstraint("notice_id", "chunk_index", name="uq_embedding_notice_chunk"),

        Index("ix_embedding_notice_chunk", "notice_id", "chunk_index"),

        # Vector index will be created via migration (HNSW/IVFFlat)

    )



    def __repr__(self) -> str:

        return f"<NoticeEmbedding(notice_id={self.notice_id}, chunk={self.chunk_index})>"