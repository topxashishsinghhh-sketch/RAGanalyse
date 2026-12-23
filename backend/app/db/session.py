"""Database session management for SQLite (sync, simple)."""
from typing import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.models.base import Base

# Create the SQLite engine. check_same_thread=False lets FastAPI use the
# connection across request threads (SQLite default is one thread per connection).
# echo=False keeps the console clean; set echo=True if you want SQL logs.
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)


def _enable_foreign_keys(dbapi_connection, connection_record):
    """Turn on SQLite foreign-key enforcement for every connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


event.listen(engine, "connect", _enable_foreign_keys)


def enable_fk(target_engine):
    """Turn on foreign-key enforcement for any engine (used in tests)."""
    event.listen(target_engine, "connect", _enable_foreign_keys)


# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and close it when done."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def _columns(table_name: str) -> set[str]:
    with engine.connect() as conn:
        rows = conn.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
    return {r[1] for r in rows}


def ensure_column(table_name: str, column: str, col_def: str) -> None:
    """Add a column to an existing SQLite table if it is not there yet."""
    with engine.connect() as conn:
        if column not in _columns(table_name):
            conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column} {col_def}"))
            conn.commit()


def migrate() -> None:
    """Idempotent schema tweaks for tables that already existed (Phase 1 -> 3)."""
    ensure_column("notices", "change_kind", "String(50) DEFAULT 'new' NOT NULL")
    ensure_column("notices", "pdf_file", "String(255) NULL")


def init_db() -> None:
    """Create all tables and the FTS5 search index."""
    # Import all models so they are registered on Base.metadata
    from app.models import (  # noqa: F401
        audit_log,
        college_structure,
        notice,
        user,
    )

    Base.metadata.create_all(bind=engine)
    migrate()

    # Create the FTS5 virtual table for keyword search on notices.
    # Also create triggers so the index stays in sync with the notices table.
    with engine.connect() as conn:
        conn.execute(
            text(
                "CREATE VIRTUAL TABLE IF NOT EXISTS notice_fts "
                "USING fts5(title, content, content=notices, content_rowid=id)"
            )
        )
        conn.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS notices_ai AFTER INSERT ON notices BEGIN "
                "INSERT INTO notice_fts(rowid, title, content) "
                "VALUES (new.id, new.title, new.content); END"
            )
        )
        conn.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS notices_ad AFTER DELETE ON notices BEGIN "
                "INSERT INTO notice_fts(notice_fts, rowid, title, content) "
                "VALUES ('delete', old.id, old.title, old.content); END"
            )
        )
        conn.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS notices_au AFTER UPDATE ON notices BEGIN "
                "INSERT INTO notice_fts(notice_fts, rowid, title, content) "
                "VALUES ('delete', old.id, old.title, old.content); "
                "INSERT INTO notice_fts(rowid, title, content) "
                "VALUES (new.id, new.title, new.content); END"
            )
        )
        conn.commit()
