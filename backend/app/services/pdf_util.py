"""PDF handling: safe save + text extraction with PyMuPDF."""
import os
import uuid
from pathlib import Path

import pymupdf  # PyMuPDF

from app.core.config import settings

UPLOAD_DIR = Path(settings.UPLOAD_DIR)


def ensure_upload_dir() -> Path:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return UPLOAD_DIR


def save_pdf(file_content: bytes, original_name: str) -> str:
    """Validate and store an uploaded PDF. Returns the stored filename."""
    ensure_upload_dir()
    if not original_name.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are allowed")
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if len(file_content) > max_bytes:
        raise ValueError(f"File too large (max {settings.MAX_FILE_SIZE_MB} MB)")
    name = f"{uuid.uuid4().hex}.pdf"
    (UPLOAD_DIR / name).write_bytes(file_content)
    return name


def extract_text(path: str) -> str:
    """Extract all text from a PDF using PyMuPDF."""
    doc = pymupdf.open(path)
    try:
        return "\n".join(page.get_text() for page in doc)
    finally:
        doc.close()
