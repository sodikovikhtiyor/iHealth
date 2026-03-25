"""Medical document ingestion and AI analysis service."""
from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Optional

import aiosqlite

from ihealth.db import repository as repo
from ihealth.db.models import Document

DOC_TYPES = {
    "1": "lab_results",
    "2": "doctor_notes",
    "3": "prescription",
    "4": "imaging",
    "5": "other",
    "lab_results": "lab_results",
    "doctor_notes": "doctor_notes",
    "prescription": "prescription",
    "imaging": "imaging",
    "other": "other",
}

DOC_TYPE_LABELS = {
    "lab_results": "Lab Results",
    "doctor_notes": "Doctor's Notes / Discharge Summary",
    "prescription": "Prescription",
    "imaging": "Imaging Report",
    "other": "Other",
}


async def ingest_document(
    db: aiosqlite.Connection,
    title: str,
    content: str,
    doc_type: str = "other",
    doc_date: Optional[str] = None,
    source_file: Optional[str] = None,
) -> Document:
    """Save a medical document to the database."""
    doc = Document(
        title=title,
        doc_type=DOC_TYPES.get(doc_type, "other"),
        doc_date=doc_date or date.today().isoformat(),
        content=content,
        source_file=source_file,
        ingested_at=datetime.now().isoformat(),
    )
    return await repo.add_document(db, doc)


async def list_documents(db: aiosqlite.Connection, limit: int = 20) -> list[Document]:
    return await repo.get_documents(db, limit=limit)


async def get_document(db: aiosqlite.Connection, doc_id: int) -> Optional[Document]:
    return await repo.get_document(db, doc_id)


async def delete_document(db: aiosqlite.Connection, doc_id: int) -> bool:
    return await repo.delete_document(db, doc_id)


def read_file_content(file_path: str) -> tuple[str, str]:
    """
    Read a file and return (content, source_file).
    Supports .txt, .md, .csv and attempts PDF extraction.
    """
    p = Path(file_path).expanduser().resolve()
    if not p.exists():
        raise FileNotFoundError(f"File not found: {p}")

    if p.suffix.lower() == ".pdf":
        content = _extract_pdf(p)
    else:
        content = p.read_text(encoding="utf-8", errors="replace")

    return content, str(p)


def _extract_pdf(path: Path) -> str:
    """Try to extract text from a PDF using PyPDF2 or pymupdf."""
    try:
        import PyPDF2
        reader = PyPDF2.PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip()
    except ImportError:
        pass

    try:
        import fitz  # pymupdf
        doc = fitz.open(str(path))
        pages = [page.get_text() for page in doc]
        return "\n".join(pages).strip()
    except ImportError:
        pass

    raise RuntimeError(
        "PDF extraction requires PyPDF2 or PyMuPDF.\n"
        "Install with: pip install PyPDF2  or  pip install pymupdf"
    )


async def analyze_document(db: aiosqlite.Connection, doc: Document) -> str:
    """Ask Claude to analyze a document in context of the user's health profile."""
    from ihealth.agent.context import build_health_context
    from ihealth.agent.prompts import build_system_prompt
    from ihealth.config import settings
    from anthropic import AsyncAnthropic

    health_context = await build_health_context(db)
    system_prompt = build_system_prompt(health_context)

    doc_type_label = DOC_TYPE_LABELS.get(doc.doc_type, doc.doc_type)
    message = (
        f"Please analyze this medical document for me. "
        f"Explain what each result means, highlight anything abnormal or concerning, "
        f"and relate findings to my health profile if relevant.\n\n"
        f"Document type: {doc_type_label}\n"
        f"Document date: {doc.doc_date}\n"
        f"Document title: {doc.title}\n\n"
        f"Content:\n{doc.content}"
    )

    client = AsyncAnthropic(api_key=settings.anthropic_api_key)
    response = await client.messages.create(
        model=settings.model,
        max_tokens=2048,
        system=system_prompt,
        messages=[{"role": "user", "content": message}],
    )
    return response.content[0].text
