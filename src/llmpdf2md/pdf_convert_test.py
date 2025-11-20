"""Tests for pdf_convert module."""

import os
import tempfile
from pathlib import Path

import fitz  # PyMuPDF
import pytest
from PIL import Image

from llmpdf2md.pdf_convert import (
    ConvertResult,
    PageImage,
    PageSpecParser,
    PdfConverter,
    convert_pages,
)


@pytest.fixture
def sample_pdf():
    """Create a temporary PDF with 5 pages."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        doc = fitz.open()
        for i in range(5):
            page = doc.new_page(width=612, height=792)
            page.insert_text((100, 100), f"Page {i+1}")
        doc.save(f.name)
        doc.close()
        yield f.name
    os.unlink(f.name)


class TestPageSpecParser:
    """Tests for PageSpecParser class."""

    @pytest.mark.parametrize(
        "spec,total_pages,expected",
        [
            # Single page
            ("3", 10, [3]),
            # Multiple pages
            ("1,3,5", 10, [1, 3, 5]),
            # Page range
            ("2-5", 10, [2, 3, 4, 5]),
            # Mixed specification
            ("1,3,5-7,10", 10, [1, 3, 5, 6, 7, 10]),
            # All pages
            ("all", 5, [1, 2, 3, 4, 5]),
            ("ALL", 3, [1, 2, 3]),  # Case insensitive
            # Whitespace handling
            (" 1 , 3 , 5 - 7 ", 10, [1, 3, 5, 6, 7]),
            ("  10  ", 10, [10]),
            # Duplicate pages (should be deduped)
            ("1,1,2-3,3", 10, [1, 2, 3]),
            ("5,3,1,3,5", 10, [1, 3, 5]),  # Also sorted
        ],
    )
    def test_parse_valid_specs(self, spec, total_pages, expected):
        """Test parsing valid page specifications."""
        pages = PageSpecParser.parse(spec, total_pages)
        assert pages == expected

    @pytest.mark.parametrize(
        "spec,total_pages,error_match",
        [
            # Invalid page number
            ("abc", 10, "Invalid page number"),
            ("1,abc,3", 10, "Invalid page number"),
            # Page out of range
            ("15", 10, "out of range"),
            ("1,15,3", 10, "out of range"),
            # Range exceeds document length
            ("1-15", 10, "exceeds document length"),
            ("8-12", 10, "exceeds document length"),
            # Invalid range (start > end)
            ("5-2", 10, "start > end"),
            ("10-1", 10, "start > end"),
            # Invalid range format
            ("1-2-3", 10, "Invalid range format"),
            ("a-b", 10, "Invalid range format"),
            ("-5", 10, "Invalid range format"),
        ],
    )
    def test_parse_invalid_specs(self, spec, total_pages, error_match):
        """Test parsing invalid page specifications."""
        with pytest.raises(ValueError, match=error_match):
            PageSpecParser.parse(spec, total_pages)


class TestPdfConverter:
    """Tests for PdfConverter class."""

    def test_convert_single_page(self, sample_pdf):
        """Test converting single page."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with PdfConverter(sample_pdf, output_dir=tmpdir, dpi=150) as converter:
                result = converter.convert("1")

            assert len(result.pages) == 1
            assert result.pages[0].page_number == 1
            assert os.path.exists(result.pages[0].image_path)
            assert result.dpi == 150
            assert result.format == "png"

    def test_convert_multiple_pages(self, sample_pdf):
        """Test converting multiple pages."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with PdfConverter(sample_pdf, output_dir=tmpdir) as converter:
                result = converter.convert("1-3")

            assert len(result.pages) == 3
            for i, page in enumerate(result.pages, start=1):
                assert page.page_number == i
                assert os.path.exists(page.image_path)

    def test_convert_all_pages(self, sample_pdf):
        """Test converting all pages."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with PdfConverter(sample_pdf, output_dir=tmpdir) as converter:
                result = converter.convert("all")

            assert len(result.pages) == 5

    def test_default_output_dir(self, sample_pdf):
        """Test default output directory creation."""
        try:
            with PdfConverter(sample_pdf) as converter:
                result = converter.convert("1")

            expected_dir = f"{sample_pdf}.images"
            assert result.output_dir == expected_dir
            assert os.path.exists(expected_dir)
            assert os.path.isdir(expected_dir)
        finally:
            # Clean up
            if os.path.exists(f"{sample_pdf}.images"):
                for f in os.listdir(f"{sample_pdf}.images"):
                    os.unlink(os.path.join(f"{sample_pdf}.images", f))
                os.rmdir(f"{sample_pdf}.images")

    def test_custom_prefix(self, sample_pdf):
        """Test custom filename prefix."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with PdfConverter(sample_pdf, output_dir=tmpdir, prefix="test") as converter:
                result = converter.convert("1")

            filename = os.path.basename(result.pages[0].image_path)
            assert filename.startswith("test_")

    @pytest.mark.parametrize(
        "format,expected_ext",
        [
            ("png", ".png"),
            ("jpeg", ".jpg"),
        ],
    )
    def test_image_formats(self, sample_pdf, format, expected_ext):
        """Test different image formats."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with PdfConverter(sample_pdf, output_dir=tmpdir, format=format) as converter:
                result = converter.convert("1")

            assert result.format == format
            assert result.pages[0].image_path.endswith(expected_ext)
            assert os.path.exists(result.pages[0].image_path)

    def test_high_dpi(self, sample_pdf):
        """Test high DPI conversion."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with PdfConverter(sample_pdf, output_dir=tmpdir, dpi=300) as converter:
                result = converter.convert("1")

            # High DPI should produce larger images
            assert result.pages[0].width > 1200

    def test_absolute_paths(self, sample_pdf):
        """Test that all paths are absolute."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with PdfConverter(sample_pdf, output_dir=tmpdir) as converter:
                result = converter.convert("1")

            assert os.path.isabs(result.pdf_path)
            assert os.path.isabs(result.output_dir)
            assert os.path.isabs(result.pages[0].image_path)

    def test_page_image_info(self, sample_pdf):
        """Test page image information."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with PdfConverter(sample_pdf, output_dir=tmpdir) as converter:
                result = converter.convert("1")

            page = result.pages[0]
            assert page.width > 0
            assert page.height > 0
            assert page.file_size_bytes > 0
            assert page.error is None

    def test_context_manager_required(self, sample_pdf):
        """Test that converter must be used as context manager."""
        converter = PdfConverter(sample_pdf)

        with pytest.raises(RuntimeError, match="context manager"):
            converter.convert("1")

    def test_image_quality(self, sample_pdf):
        """Test that generated images are valid."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with PdfConverter(sample_pdf, output_dir=tmpdir) as converter:
                result = converter.convert("1")

            # Verify image can be opened
            img = Image.open(result.pages[0].image_path)
            assert img.width == result.pages[0].width
            assert img.height == result.pages[0].height


class TestPageImage:
    """Tests for PageImage dataclass."""

    def test_to_json_success(self):
        """Test JSON serialization for successful page."""
        page = PageImage(
            page_number=1,
            image_path="/path/to/image.png",
            width=1200,
            height=1600,
            file_size_bytes=100000,
        )

        json_data = page.to_json()

        assert json_data["page_number"] == 1
        assert json_data["image_path"] == "/path/to/image.png"
        assert json_data["width"] == 1200
        # No error field should be present or it should be None
        assert "error" not in json_data or json_data.get("error") is None

    def test_to_json_with_error(self):
        """Test JSON serialization for failed page."""
        page = PageImage(
            page_number=1,
            image_path="",
            width=0,
            height=0,
            file_size_bytes=0,
            error="Failed to render",
        )

        json_data = page.to_json()

        assert json_data["page_number"] == 1
        assert json_data["image_path"] is None
        assert json_data["error"] == "Failed to render"


class TestConvertResult:
    """Tests for ConvertResult dataclass."""

    def test_to_json(self):
        """Test JSON serialization."""
        result = ConvertResult(
            pdf_path="/path/to/file.pdf",
            output_dir="/path/to/output",
            format="png",
            dpi=150,
            pages=[
                PageImage(
                    page_number=1,
                    image_path="/path/to/page_001.png",
                    width=1200,
                    height=1600,
                    file_size_bytes=100000,
                )
            ],
        )

        json_data = result.to_json()

        assert json_data["pdf_path"] == "/path/to/file.pdf"
        assert json_data["format"] == "png"
        assert json_data["dpi"] == 150
        assert len(json_data["pages"]) == 1


class TestConvertPages:
    """Tests for convert_pages factory function."""

    def test_factory_function(self, sample_pdf):
        """Test factory function."""
        with tempfile.TemporaryDirectory() as tmpdir:
            result = convert_pages(sample_pdf, "1", output_dir=tmpdir)

        assert isinstance(result, ConvertResult)
        assert len(result.pages) == 1
        assert os.path.isabs(result.pdf_path)
