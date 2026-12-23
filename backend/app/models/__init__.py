"""Database models package - imports all model modules to register them with SQLAlchemy."""
import app.models.audit_log  # noqa: F401
import app.models.college_structure  # noqa: F401
import app.models.notice  # noqa: F401
import app.models.user  # noqa: F401

# Re-export Base for convenience
from app.models.base import Base

__all__ = [
    "Base",
    "audit_log",
    "college_structure",
    "notice",
    "user",
]