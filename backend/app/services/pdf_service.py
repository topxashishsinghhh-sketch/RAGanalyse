"""PDF processing service using PyMuPDF."""
import re

import fitz  # PyMuPDF
from typing import Dict, Any, List
import io

from fastapi import UploadFile


class PDFService:
    """Service for extracting text and metadata from PDF files."""

    def __init__(self):
        pass

    async def extract_text(self, file: UploadFile) -> tuple[str, Dict[str, Any]]:
        """Extract text content and metadata from PDF."""
        content = await file.read()
        await file.seek(0)

        doc = fitz.open(stream=content, filetype="pdf")
        try:
            text_parts = []
            metadata = {
                "page_count": doc.page_count,
                "title": doc.metadata.get("title", ""),
                "author": doc.metadata.get("author", ""),
                "subject": doc.metadata.get("subject", ""),
                "creator": doc.metadata.get("creator", ""),
            }

            for page_num in range(doc.page_count):
                page = doc[page_num]
                text = page.get_text()
                if text.strip():
                    text_parts.append(f"[Page {page_num + 1}]\n{text}")

            full_text = "\n\n".join(text_parts)

            # Generate summary from first few pages
            summary = self._generate_summary(doc)

            metadata["summary"] = summary

            return full_text, metadata
        finally:
            doc.close()

    def _generate_summary(self, doc: fitz.Document, max_chars: int = 500) -> str:
        """Generate a summary from the first few pages."""
        text_parts = []
        for page_num in range(min(3, doc.page_count)):
            page = doc[page_num]
            text = page.get_text()
            if text.strip():
                text_parts.append(text[:max_chars // 3])

        summary = " ".join(text_parts)
        if len(summary) > max_chars:
            summary = summary[:max_chars] + "..."

        return summary

    def extract_page_chunks(self, text: str, chunk_size: int = 512, chunk_overlap: int = 50) -> List[Dict[str, Any]]:
        """Chunk page by page so every chunk can be cited with its page number."""
        parts = re.split(r"\[Page (\d+)\]\n", text)
        pages = [(None, parts[0])] + [(int(n), body) for n, body in zip(parts[1::2], parts[2::2])]
        chunks: List[Dict[str, Any]] = []
        for page, body in pages:
            for chunk in self.extract_chunks(body, chunk_size, chunk_overlap):
                chunks.append({**chunk, "chunk_index": len(chunks), "page_number": page})
        return chunks

    def extract_chunks(
        self,
        text: str,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
    ) -> List[Dict[str, Any]]:
        """Split text into overlapping chunks with metadata."""
        # Reject invalid chunk_overlap
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be less than chunk_size")
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")

        chunks = []
        start = 0

        while start < len(text):
            end = min(start + chunk_size, len(text))

            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence end within last 100 chars
                search_start = max(start, end - 100)
                last_period = text.rfind(".", search_start, end)
                last_newline = text.rfind("\n", search_start, end)
                break_point = max(last_period, last_newline)
                if break_point > start:
                    end = break_point + 1

            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append({
                    "chunk_index": len(chunks),
                    "text": chunk_text,
                    "start_char": start,
                    "end_char": end,
                })

            # Advance start position - if we've reached the end, stop
            if end >= len(text):
                break
            # Otherwise advance, ensuring we always make progress
            start = max(end - chunk_overlap, start + 1)

        return chunks