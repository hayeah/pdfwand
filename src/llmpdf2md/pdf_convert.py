"""PDF page extraction to images."""

import os
import re
from dataclasses import dataclass
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image


@dataclass
class PageImage:
    """Information about an extracted page image."""

    page_number: int
    image_path: str
    width: int
    height: int
    file_size_bytes: int
    error: str | None = None

    def to_json(self) -> dict:
        """Convert to JSON-serializable dict."""
        result = {
            "page_number": self.page_number,
            "image_path": self.image_path if not self.error else None,
            "width": self.width,
            "height": self.height,
            "file_size_bytes": self.file_size_bytes,
        }
        if self.error:
            result["error"] = self.error
        return result


@dataclass
class ConvertResult:
    """Result of PDF to image conversion."""

    pdf_path: str
    output_dir: str
    format: str
    dpi: int
    pages: list[PageImage]

    def to_json(self) -> dict:
        """Convert to JSON-serializable dict."""
        return {
            "pdf_path": self.pdf_path,
            "output_dir": self.output_dir,
            "format": self.format,
            "dpi": self.dpi,
            "pages": [page.to_json() for page in self.pages],
        }


class PageSpecParser:
    """Parses page specification strings."""

    @staticmethod
    def parse(spec: str, total_pages: int) -> list[int]:
        """
        Parse page specification into list of page numbers.

        Args:
            spec: Page specification (e.g., "1", "1,3,5", "1-5", "all")
            total_pages: Total number of pages in PDF

        Returns:
            List of 1-indexed page numbers

        Raises:
            ValueError: If page spec is invalid or pages out of range
        """
        spec = spec.strip().lower()

        if spec == "all":
            return list(range(1, total_pages + 1))

        pages = set()

        # Split by commas
        parts = spec.split(",")

        for part in parts:
            part = part.strip()

            # Check if it's a range
            if "-" in part:
                # Handle spaces around hyphen (e.g., "5 - 7")
                range_parts = [p.strip() for p in part.split("-")]
                if len(range_parts) != 2 or not all(p.isdigit() for p in range_parts):
                    raise ValueError(f"Invalid range format: {part}")

                start = int(range_parts[0])
                end = int(range_parts[1])

                if start > end:
                    raise ValueError(f"Invalid range: {start}-{end} (start > end)")
                if start < 1 or end > total_pages:
                    raise ValueError(
                        f"Page range {start}-{end} exceeds document length ({total_pages} pages)"
                    )

                pages.update(range(start, end + 1))
            else:
                # Single page number
                if not part.isdigit():
                    raise ValueError(f"Invalid page number: {part}")

                page_num = int(part)
                if page_num < 1 or page_num > total_pages:
                    raise ValueError(
                        f"Page {page_num} out of range (PDF has {total_pages} pages)"
                    )

                pages.add(page_num)

        return sorted(list(pages))


class PdfConverter:
    """Converts PDF pages to images."""

    def __init__(
        self,
        pdf_path: str,
        output_dir: str | None = None,
        format: str = "png",
        dpi: int = 150,
        prefix: str = "page",
    ):
        """
        Initialize PDF converter.

        Args:
            pdf_path: Path to PDF file (relative or absolute)
            output_dir: Output directory (default: <pdf_path>.images)
            format: Image format (png or jpeg)
            dpi: Resolution in DPI
            prefix: Filename prefix
        """
        self.pdf_path = os.path.abspath(pdf_path)
        self.format = format.lower()
        self.dpi = dpi
        self.prefix = prefix

        # Set output directory
        if output_dir:
            self.output_dir = os.path.abspath(output_dir)
        else:
            self.output_dir = f"{self.pdf_path}.images"

        self._doc: fitz.Document | None = None

    def __enter__(self) -> "PdfConverter":
        """Context manager entry."""
        self._doc = fitz.open(self.pdf_path)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit."""
        if self._doc:
            self._doc.close()

    def convert(self, page_spec: str) -> ConvertResult:
        """
        Convert specified pages to images.

        Args:
            page_spec: Page specification (e.g., "1", "1,3,5", "1-5", "all")

        Returns:
            ConvertResult with information about extracted images
        """
        if not self._doc:
            raise RuntimeError("PdfConverter must be used as context manager")

        # Parse page specification
        total_pages = len(self._doc)
        page_numbers = PageSpecParser.parse(page_spec, total_pages)

        # Create output directory
        os.makedirs(self.output_dir, exist_ok=True)

        # Extract pages
        pages = []
        for page_num in page_numbers:
            page_image = self._extract_page(page_num)
            pages.append(page_image)

        return ConvertResult(
            pdf_path=self.pdf_path,
            output_dir=self.output_dir,
            format=self.format,
            dpi=self.dpi,
            pages=pages,
        )

    def _extract_page(self, page_num: int) -> PageImage:
        """
        Extract a single page as an image.

        Args:
            page_num: 1-indexed page number

        Returns:
            PageImage with information about extracted image
        """
        if not self._doc:
            raise RuntimeError("PdfConverter must be used as context manager")

        try:
            # Get page (convert from 1-indexed to 0-indexed)
            page = self._doc[page_num - 1]

            # Calculate zoom factor based on DPI
            # PDF default is 72 DPI
            zoom = self.dpi / 72.0
            mat = fitz.Matrix(zoom, zoom)

            # Render page to pixmap
            pix = page.get_pixmap(matrix=mat)

            # Convert to PIL Image
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            # Generate filename
            ext = "png" if self.format == "png" else "jpg"
            filename = f"{self.prefix}_{page_num:03d}.{ext}"
            image_path = os.path.join(self.output_dir, filename)

            # Save image
            if self.format == "png":
                img.save(image_path, "PNG", optimize=True)
            else:
                img.save(image_path, "JPEG", quality=85, optimize=True)

            # Get file size
            file_size = os.path.getsize(image_path)

            return PageImage(
                page_number=page_num,
                image_path=image_path,
                width=pix.width,
                height=pix.height,
                file_size_bytes=file_size,
            )

        except Exception as e:
            # Return error page
            return PageImage(
                page_number=page_num,
                image_path="",
                width=0,
                height=0,
                file_size_bytes=0,
                error=f"Failed to render page: {str(e)}",
            )


def convert_pages(
    pdf_path: str,
    page_spec: str,
    output_dir: str | None = None,
    format: str = "png",
    dpi: int = 150,
    prefix: str = "page",
) -> ConvertResult:
    """
    Factory function to convert PDF pages to images.

    Args:
        pdf_path: Path to PDF file (relative or absolute)
        page_spec: Page specification (e.g., "1", "1,3,5", "1-5", "all")
        output_dir: Output directory (default: <pdf_path>.images)
        format: Image format (png or jpeg)
        dpi: Resolution in DPI
        prefix: Filename prefix

    Returns:
        ConvertResult with information about extracted images
    """
    with PdfConverter(pdf_path, output_dir, format, dpi, prefix) as converter:
        return converter.convert(page_spec)
