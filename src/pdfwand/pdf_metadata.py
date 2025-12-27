"""PDF document metadata extraction."""

import os
from dataclasses import dataclass

import fitz  # PyMuPDF

from pdfwand.common import JsonMixin


@dataclass
class PdfMetadata(JsonMixin):
    """PDF document metadata."""

    path: str
    title: str | None
    author: str | None
    subject: str | None
    keywords: str | None
    creator: str | None
    producer: str | None
    creation_date: str | None
    modification_date: str | None
    format: str | None
    encryption: str | None
    total_pages: int


def pdf_metadata(pdf_path: str) -> PdfMetadata:
    """
    Extract metadata from a PDF file.

    Args:
        pdf_path: Path to PDF file (relative or absolute)

    Returns:
        PdfMetadata object with document metadata
    """
    abs_path = os.path.abspath(pdf_path)

    with fitz.open(abs_path) as doc:
        meta = doc.metadata

        return PdfMetadata(
            path=abs_path,
            title=meta.get("title") or None,
            author=meta.get("author") or None,
            subject=meta.get("subject") or None,
            keywords=meta.get("keywords") or None,
            creator=meta.get("creator") or None,
            producer=meta.get("producer") or None,
            creation_date=meta.get("creationDate") or None,
            modification_date=meta.get("modDate") or None,
            format=meta.get("format") or None,
            encryption=meta.get("encryption") or None,
            total_pages=len(doc),
        )
