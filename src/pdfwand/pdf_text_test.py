"""Tests for pdf_text module."""

import os
import tempfile

import fitz  # PyMuPDF
import pytest

from pdfwand.pdf_text import (
    PageText,
    PdfTextExtractor,
    PdfTextResult,
    pdf_text,
)


@pytest.fixture
def sample_pdf():
    """Create a temporary PDF with 3 pages of text."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        doc = fitz.open()
        for i in range(3):
            page = doc.new_page(width=612, height=792)
            page.insert_text((100, 100), f"This is page {i+1} content.")
        doc.save(f.name)
        doc.close()
        yield f.name
    os.unlink(f.name)


@pytest.fixture
def empty_pdf():
    """Create a temporary PDF with no text."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        doc = fitz.open()
        page = doc.new_page(width=612, height=792)
        doc.save(f.name)
        doc.close()
        yield f.name
    os.unlink(f.name)


class TestPdfTextExtractor:
    """Tests for PdfTextExtractor class."""

    def test_extract_all_pages(self, sample_pdf):
        """Test extracting text from all pages."""
        with PdfTextExtractor(sample_pdf) as extractor:
            result = extractor.extract("all")

        assert result.total_pages == 3
        assert len(result.pages) == 3
        assert result.total_chars > 0

        for i, page in enumerate(result.pages, start=1):
            assert page.page_number == i
            assert f"page {i}" in page.text

    def test_extract_single_page(self, sample_pdf):
        """Test extracting text from a single page."""
        with PdfTextExtractor(sample_pdf) as extractor:
            result = extractor.extract("2")

        assert len(result.pages) == 1
        assert result.pages[0].page_number == 2
        assert "page 2" in result.pages[0].text

    def test_extract_page_range(self, sample_pdf):
        """Test extracting text from a range of pages."""
        with PdfTextExtractor(sample_pdf) as extractor:
            result = extractor.extract("1-2")

        assert len(result.pages) == 2
        assert result.pages[0].page_number == 1
        assert result.pages[1].page_number == 2

    def test_extract_empty_pdf(self, empty_pdf):
        """Test extracting text from PDF with no text."""
        with PdfTextExtractor(empty_pdf) as extractor:
            result = extractor.extract("all")

        assert len(result.pages) == 1
        assert result.pages[0].char_count == 0
        assert result.total_chars == 0

    def test_absolute_path_conversion(self, sample_pdf):
        """Test that relative paths are converted to absolute."""
        rel_path = os.path.basename(sample_pdf)
        cwd = os.getcwd()

        try:
            os.chdir(os.path.dirname(sample_pdf))
            with PdfTextExtractor(rel_path) as extractor:
                result = extractor.extract("1")

            assert os.path.isabs(result.pdf_path)
        finally:
            os.chdir(cwd)

    def test_context_manager_required(self, sample_pdf):
        """Test that extractor must be used as context manager."""
        extractor = PdfTextExtractor(sample_pdf)

        with pytest.raises(RuntimeError, match="context manager"):
            extractor.extract("1")

    def test_char_count_accuracy(self, sample_pdf):
        """Test that char counts are accurate."""
        with PdfTextExtractor(sample_pdf) as extractor:
            result = extractor.extract("all")

        total = sum(page.char_count for page in result.pages)
        assert result.total_chars == total

        for page in result.pages:
            assert page.char_count == len(page.text)


class TestPageText:
    """Tests for PageText dataclass."""

    def test_to_dict(self):
        """Test dict serialization."""
        page = PageText(
            page_number=1,
            text="Hello world",
            char_count=11,
        )

        data = page.to_dict()

        assert data["page_number"] == 1
        assert data["text"] == "Hello world"
        assert data["char_count"] == 11


class TestPdfTextResult:
    """Tests for PdfTextResult dataclass."""

    def test_to_dict(self):
        """Test dict serialization."""
        result = PdfTextResult(
            pdf_path="/test/file.pdf",
            total_pages=2,
            pages=[
                PageText(page_number=1, text="Page 1", char_count=6),
                PageText(page_number=2, text="Page 2", char_count=6),
            ],
            total_chars=12,
        )

        data = result.to_dict()

        assert data["pdf_path"] == "/test/file.pdf"
        assert data["total_pages"] == 2
        assert len(data["pages"]) == 2
        assert data["total_chars"] == 12


class TestPdfText_Factory:
    """Tests for pdf_text factory function."""

    def test_factory_function(self, sample_pdf):
        """Test factory function."""
        result = pdf_text(sample_pdf, "1")

        assert isinstance(result, PdfTextResult)
        assert os.path.isabs(result.pdf_path)
        assert len(result.pages) == 1

    def test_factory_default_all_pages(self, sample_pdf):
        """Test factory function defaults to all pages."""
        result = pdf_text(sample_pdf)

        assert len(result.pages) == 3
