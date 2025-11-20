"""Tests for pdf_info module."""

import os
import tempfile
from pathlib import Path

import fitz  # PyMuPDF
import pytest

from llmpdf2md.pdf_info import (
    DetectionMethod,
    PageDimensions,
    PdfInfo,
    PdfInfoExtractor,
    pdf_info,
)


@pytest.fixture
def scanned_pdf():
    """Create a temporary scanned PDF (no text)."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        doc = fitz.open()
        page = doc.new_page(width=612, height=792)
        # Add a rectangle (image placeholder) but no text
        page.draw_rect(fitz.Rect(100, 100, 200, 200), color=(0, 0, 0), fill=(0.8, 0.8, 0.8))
        doc.save(f.name)
        doc.close()
        yield f.name
    os.unlink(f.name)


@pytest.fixture
def text_pdf():
    """Create a temporary PDF with text."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        doc = fitz.open()
        page = doc.new_page(width=612, height=792)
        # Add text to the page
        text = "This is a test document with plenty of text content."
        page.insert_text((100, 100), text)
        doc.save(f.name)
        doc.close()
        yield f.name
    os.unlink(f.name)


class TestPdfInfoExtractor:
    """Tests for PdfInfoExtractor class."""

    def test_detect_scanned_pdf(self, scanned_pdf):
        """Test detection of scanned PDF."""
        with PdfInfoExtractor(scanned_pdf) as extractor:
            result = extractor.info()

        assert result.is_scanned is True
        assert result.has_text_layer is False
        assert result.text_coverage_percent == 0.0
        assert result.detection_method == DetectionMethod.NO_TEXT_FOUND

    def test_detect_text_pdf(self, text_pdf):
        """Test detection of PDF with text."""
        with PdfInfoExtractor(text_pdf) as extractor:
            result = extractor.info()

        assert result.is_scanned is False
        assert result.has_text_layer is True
        assert result.text_coverage_percent > 50.0
        assert result.detection_method == DetectionMethod.HAS_TEXT_LAYER

    def test_absolute_path_conversion(self, scanned_pdf):
        """Test that relative paths are converted to absolute."""
        # Get relative path
        rel_path = os.path.basename(scanned_pdf)
        cwd = os.getcwd()

        try:
            os.chdir(os.path.dirname(scanned_pdf))
            with PdfInfoExtractor(rel_path) as extractor:
                result = extractor.info()

            assert os.path.isabs(result.path)
        finally:
            os.chdir(cwd)

    def test_page_dimensions(self, scanned_pdf):
        """Test page dimension extraction."""
        with PdfInfoExtractor(scanned_pdf) as extractor:
            result = extractor.info()

        assert result.page_dimensions.width == 612.0
        assert result.page_dimensions.height == 792.0
        assert result.page_dimensions.unit == "points"

    def test_context_manager_required(self, scanned_pdf):
        """Test that extractor must be used as context manager."""
        extractor = PdfInfoExtractor(scanned_pdf)

        with pytest.raises(RuntimeError, match="context manager"):
            extractor.info()

    @pytest.mark.parametrize(
        "total_pages,expected_indices",
        [
            (1, [0]),
            (2, [0, 1]),
            (10, [0, 5, 9]),
            (100, [0, 50, 99]),
            (250, [0, 125, 249]),
        ],
    )
    def test_sample_page_indices(self, scanned_pdf, total_pages, expected_indices):
        """Test sample page selection for different document sizes."""
        with PdfInfoExtractor(scanned_pdf) as extractor:
            indices = extractor._sample_page_indices(total_pages)

        assert indices == expected_indices


class TestPdfInfo:
    """Tests for PdfInfo dataclass."""

    def test_to_dict(self):
        """Test dict serialization."""
        info = PdfInfo(
            path="/test/file.pdf",
            total_pages=10,
            is_scanned=True,
            has_text_layer=False,
            text_coverage_percent=0.0,
            page_dimensions=PageDimensions(width=612, height=792, unit="points"),
            detection_method=DetectionMethod.NO_TEXT_FOUND,
        )

        json_data = info.to_dict()

        assert json_data["path"] == "/test/file.pdf"
        assert json_data["total_pages"] == 10
        assert json_data["is_scanned"] is True
        assert json_data["detection_method"] == DetectionMethod.NO_TEXT_FOUND

    @pytest.mark.parametrize(
        "is_scanned,detection_method,expected_desc",
        [
            (True, DetectionMethod.NO_TEXT_FOUND, "no text layer detected"),
            (True, DetectionMethod.LOW_TEXT_COVERAGE, "low text coverage"),
            (True, DetectionMethod.OCR_ARTIFACTS, "OCR artifacts detected"),
            (False, DetectionMethod.HAS_TEXT_LAYER, "text layer present"),
        ],
    )
    def test_to_text_descriptions(self, is_scanned, detection_method, expected_desc):
        """Test text serialization with different detection methods."""
        info = PdfInfo(
            path="/test/file.pdf",
            total_pages=10,
            is_scanned=is_scanned,
            has_text_layer=not is_scanned,
            text_coverage_percent=0.0 if is_scanned else 85.0,
            page_dimensions=PageDimensions(width=612, height=792, unit="points"),
            detection_method=detection_method,
        )

        text = info.to_text()

        assert "/test/file.pdf" in text
        assert "10" in text
        assert ("Yes" if is_scanned else "No") in text
        assert expected_desc in text


class TestPdfInfo_Factory:
    """Tests for pdf_info factory function."""

    def test_factory_function(self, scanned_pdf):
        """Test factory function."""
        result = pdf_info(scanned_pdf)

        assert isinstance(result, PdfInfo)
        assert os.path.isabs(result.path)
