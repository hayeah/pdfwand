"""Tests for pdf_images module."""

import os
from pathlib import Path

import pytest

from llmpdf2md.pdf_images import (
    ImageInfo,
    PdfImagesExtractor,
    PdfImagesInfo,
    pdf_images,
)


@pytest.fixture
def alice_pdf():
    """Path to Alice in Wonderland test PDF."""
    test_path = Path(__file__).parent / "testdata" / "Alice in Wonderland.pdf"
    if not test_path.exists():
        pytest.skip(f"Test PDF not found: {test_path}")
    return str(test_path)


class TestPdfImagesExtractor:
    """Tests for PdfImagesExtractor class."""

    def test_extract_images_alice(self, alice_pdf):
        """Test image extraction from Alice in Wonderland PDF."""
        with PdfImagesExtractor(alice_pdf) as extractor:
            result = extractor.list_images()

        assert result.total_images == 63
        assert len(result.images) == 63

    def test_image_info_structure(self, alice_pdf):
        """Test that image info contains expected fields."""
        with PdfImagesExtractor(alice_pdf) as extractor:
            result = extractor.list_images()

        first_image = result.images[0]
        assert first_image.page == 1
        assert first_image.num == 0
        assert first_image.width > 0
        assert first_image.height > 0
        assert first_image.colorspace in ["rgb", "gray", "cmyk"]
        assert first_image.comp > 0
        assert first_image.bpc > 0
        assert first_image.encoding in ["jpeg", "png", "jp2", "jbig2"]
        assert first_image.xref > 0
        assert first_image.size > 0

    def test_image_numbering(self, alice_pdf):
        """Test that images are numbered sequentially."""
        with PdfImagesExtractor(alice_pdf) as extractor:
            result = extractor.list_images()

        for i, img in enumerate(result.images):
            assert img.num == i

    def test_absolute_path_conversion(self, alice_pdf):
        """Test that relative paths are converted to absolute."""
        rel_path = os.path.basename(alice_pdf)
        cwd = os.getcwd()

        try:
            os.chdir(os.path.dirname(alice_pdf))
            with PdfImagesExtractor(rel_path) as extractor:
                result = extractor.list_images()

            assert os.path.isabs(result.pdf_path)
        finally:
            os.chdir(cwd)

    def test_context_manager_required(self, alice_pdf):
        """Test that extractor must be used as context manager."""
        extractor = PdfImagesExtractor(alice_pdf)

        with pytest.raises(RuntimeError, match="context manager"):
            extractor.list_images()


class TestImageInfo:
    """Tests for ImageInfo dataclass."""

    def test_to_dict(self):
        """Test dict serialization."""
        info = ImageInfo(
            page=1,
            num=0,
            width=1000,
            height=2000,
            colorspace="rgb",
            comp=3,
            bpc=8,
            encoding="jpeg",
            interpolate=False,
            xref=5,
            x_ppi=72,
            y_ppi=72,
            size=50000,
        )

        json_data = info.to_dict()

        assert json_data["page"] == 1
        assert json_data["num"] == 0
        assert json_data["width"] == 1000
        assert json_data["height"] == 2000
        assert json_data["colorspace"] == "rgb"
        assert json_data["comp"] == 3
        assert json_data["bpc"] == 8
        assert json_data["encoding"] == "jpeg"
        assert json_data["interpolate"] is False
        assert json_data["xref"] == 5
        assert json_data["x_ppi"] == 72
        assert json_data["y_ppi"] == 72
        assert json_data["size"] == 50000


class TestPdfImagesInfo:
    """Tests for PdfImagesInfo dataclass."""

    def test_to_dict(self):
        """Test dict serialization."""
        images = [
            ImageInfo(
                page=1,
                num=0,
                width=1000,
                height=2000,
                colorspace="rgb",
                comp=3,
                bpc=8,
                encoding="jpeg",
                interpolate=False,
                xref=5,
                x_ppi=72,
                y_ppi=72,
                size=50000,
            ),
            ImageInfo(
                page=2,
                num=1,
                width=800,
                height=1200,
                colorspace="gray",
                comp=1,
                bpc=8,
                encoding="png",
                interpolate=True,
                xref=10,
                x_ppi=150,
                y_ppi=150,
                size=30000,
            ),
        ]

        info = PdfImagesInfo(
            pdf_path="/test/file.pdf",
            total_images=2,
            images=images,
        )

        json_data = info.to_dict()

        assert json_data["pdf_path"] == "/test/file.pdf"
        assert json_data["total_images"] == 2
        assert len(json_data["images"]) == 2
        assert json_data["images"][0]["page"] == 1
        assert json_data["images"][1]["page"] == 2


class TestPdfImages_Factory:
    """Tests for pdf_images factory function."""

    def test_factory_function(self, alice_pdf):
        """Test factory function."""
        result = pdf_images(alice_pdf)

        assert isinstance(result, PdfImagesInfo)
        assert os.path.isabs(result.pdf_path)
        assert result.total_images == 63
