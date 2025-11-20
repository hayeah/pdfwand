"""PDF information extraction and scanned PDF detection."""

import os
from dataclasses import dataclass
from enum import Enum

import fitz  # PyMuPDF


class DetectionMethod(str, Enum):
    """Method used to detect if PDF is scanned."""

    NO_TEXT_FOUND = "no_text_found"
    LOW_TEXT_COVERAGE = "low_text_coverage"
    OCR_ARTIFACTS = "ocr_artifacts"
    HAS_TEXT_LAYER = "has_text_layer"


@dataclass
class PageDimensions:
    """PDF page dimensions."""

    width: float
    height: float
    unit: str = "points"


@dataclass
class PdfInfo:
    """PDF metadata and scanned detection result."""

    path: str
    total_pages: int
    is_scanned: bool
    has_text_layer: bool
    text_coverage_percent: float
    page_dimensions: PageDimensions
    detection_method: DetectionMethod

    def to_json(self) -> dict:
        """Convert to JSON-serializable dict."""
        return {
            "path": self.path,
            "total_pages": self.total_pages,
            "is_scanned": self.is_scanned,
            "has_text_layer": self.has_text_layer,
            "text_coverage_percent": self.text_coverage_percent,
            "page_dimensions": {
                "width": self.page_dimensions.width,
                "height": self.page_dimensions.height,
                "unit": self.page_dimensions.unit,
            },
            "detection_method": self.detection_method.value,
        }

    def to_text(self) -> str:
        """Convert to human-readable text format."""
        scanned_status = "Yes" if self.is_scanned else "No"
        if self.is_scanned:
            if self.detection_method == DetectionMethod.NO_TEXT_FOUND:
                scanned_desc = "no text layer detected"
            elif self.detection_method == DetectionMethod.LOW_TEXT_COVERAGE:
                scanned_desc = "low text coverage"
            else:
                scanned_desc = "OCR artifacts detected"
        else:
            scanned_desc = "text layer present"

        return f"""PDF Information:
  Path: {self.path}
  Total Pages: {self.total_pages}
  Scanned PDF: {scanned_status} ({scanned_desc})
  Text Coverage: {self.text_coverage_percent:.1f}%
  Page Dimensions: {self.page_dimensions.width:.0f} x {self.page_dimensions.height:.0f} {self.page_dimensions.unit}"""


class PdfInfoExtractor:
    """Extracts PDF metadata and detects scanned PDFs."""

    def __init__(self, pdf_path: str):
        """Initialize with PDF path."""
        self.pdf_path = os.path.abspath(pdf_path)
        self._doc: fitz.Document | None = None

    def __enter__(self) -> "PdfInfoExtractor":
        """Context manager entry."""
        self._doc = fitz.open(self.pdf_path)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit."""
        if self._doc:
            self._doc.close()

    def extract_info(self) -> PdfInfo:
        """Extract PDF information and detect if scanned."""
        if not self._doc:
            raise RuntimeError("PdfInfoExtractor must be used as context manager")

        total_pages = len(self._doc)

        # Get page dimensions from first page
        first_page = self._doc[0]
        rect = first_page.rect
        page_dims = PageDimensions(width=rect.width, height=rect.height)

        # Sample pages for text detection
        sample_indices = self._get_sample_page_indices(total_pages)
        text_coverage, detection_method = self._analyze_text_coverage(sample_indices)

        has_text_layer = text_coverage > 0.0
        is_scanned = text_coverage < 5.0  # Less than 5% text coverage = likely scanned

        return PdfInfo(
            path=self.pdf_path,
            total_pages=total_pages,
            is_scanned=is_scanned,
            has_text_layer=has_text_layer,
            text_coverage_percent=text_coverage,
            page_dimensions=page_dims,
            detection_method=detection_method,
        )

    def _get_sample_page_indices(self, total_pages: int) -> list[int]:
        """Get indices of pages to sample (first, middle, last)."""
        if total_pages == 1:
            return [0]
        elif total_pages == 2:
            return [0, 1]
        else:
            middle = total_pages // 2
            return [0, middle, total_pages - 1]

    def _analyze_text_coverage(self, page_indices: list[int]) -> tuple[float, DetectionMethod]:
        """
        Analyze text coverage on sample pages.

        Returns:
            Tuple of (coverage_percent, detection_method)
        """
        if not self._doc:
            raise RuntimeError("PdfInfoExtractor must be used as context manager")

        total_chars = 0
        pages_with_text = 0

        for idx in page_indices:
            page = self._doc[idx]
            text = page.get_text()

            if text and text.strip():
                total_chars += len(text.strip())
                pages_with_text += 1

        # If no text found at all
        if total_chars == 0:
            return 0.0, DetectionMethod.NO_TEXT_FOUND

        # Calculate coverage based on pages with text
        coverage_percent = (pages_with_text / len(page_indices)) * 100

        # Check for OCR artifacts (very short gibberish text)
        if coverage_percent < 5.0 and total_chars < 50:
            return coverage_percent, DetectionMethod.OCR_ARTIFACTS
        elif coverage_percent < 5.0:
            return coverage_percent, DetectionMethod.LOW_TEXT_COVERAGE
        else:
            return coverage_percent, DetectionMethod.HAS_TEXT_LAYER


def get_pdf_info(pdf_path: str) -> PdfInfo:
    """
    Factory function to get PDF information.

    Args:
        pdf_path: Path to PDF file (relative or absolute)

    Returns:
        PdfInfo object with metadata and scanned detection
    """
    with PdfInfoExtractor(pdf_path) as extractor:
        return extractor.extract_info()
