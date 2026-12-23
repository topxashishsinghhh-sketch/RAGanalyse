"""Base class for all SQLAlchemy models."""
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""

    pass


# Reusable timestamp columns
created_at_col = mapped_column(
    DateTime(timezone=True), server_default=func.now(), nullable=False
)
updated_at_col = mapped_column(
    DateTime(timezone=True),
    server_default=func.now(),
    onupdate=func.now(),
    nullable=False,
)
