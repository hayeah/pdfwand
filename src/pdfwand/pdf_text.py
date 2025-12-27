"""PDF text extraction."""

import os
from dataclasses import dataclass

import fitz  # PyMuPDF

from pdfwand.common import JsonMixin


@dataclass
class PageText(JsonMixin):
    """Text content from a single page."""

    page_number: int
    text: str
    char_count: int


@dataclass
class PdfTextResult(JsonMixin):
    """Result of PDF text extraction."""

    pdf_path: str
    total_pages: int
    pages: list[PageText]
    total_chars: int


class PdfTextExtractor:
    """Extracts text from PDF pages."""

    def __init__(self, pdf_path: str):
        """Initialize with PDF path."""
        self.pdf_path = os.path.abspath(pdf_path)
        self._doc: fitz.Document | None = None

    def __enter__(self) -> "PdfTextExtractor":
        """Context manager entry."""
        self._doc = fitz.open(self.pdf_path)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit."""
        if self._doc:
            self._doc.close()

    def extract(self, page_spec: str = "all") -> PdfTextResult:
        """
        Extract text from specified pages.

        Args:
            page_spec: Page specification (e.g., "1", "1,3,5", "1-5", "all")

        Returns:
            PdfTextResult with extracted text
        """
        if not self._doc:
            raise RuntimeError("PdfTextExtractor must be used as context manager")

        from pdfwand.pdf_convert import PageSpecParser

        total_pages = len(self._doc)
        page_numbers = PageSpecParser.parse(page_spec, total_pages)

        pages = []
        total_chars = 0

        for page_num in page_numbers:
            page = self._doc[page_num - 1]  # Convert to 0-indexed
            text = page.get_text()
            char_count = len(text)
            total_chars += char_count

            pages.append(
                PageText(
                    page_number=page_num,
                    text=text,
                    char_count=char_count,
                )
            )

        return PdfTextResult(
            pdf_path=self.pdf_path,
            total_pages=total_pages,
            pages=pages,
            total_chars=total_chars,
        )


def pdf_text(pdf_path: str, page_spec: str = "all") -> PdfTextResult:
    """
    Factory function to extract text from a PDF.

    Args:
        pdf_path: Path to PDF file (relative or absolute)
        page_spec: Page specification (e.g., "1", "1,3,5", "1-5", "all")

    Returns:
        PdfTextResult with extracted text
    """
    with PdfTextExtractor(pdf_path) as extractor:
        return extractor.extract(page_spec)
