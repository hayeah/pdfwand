"""PDF image extraction and listing."""

import os
from dataclasses import dataclass

import fitz  # PyMuPDF

from llmpdf2md.common import JsonMixin


@dataclass
class ImageInfo(JsonMixin):
    """Information about a single image in a PDF."""

    page: int
    num: int
    width: int
    height: int
    colorspace: str
    comp: int
    bpc: int
    encoding: str
    interpolate: bool
    xref: int
    x_ppi: int
    y_ppi: int
    size: int


@dataclass
class PdfImagesInfo(JsonMixin):
    """Collection of all images in a PDF."""

    pdf_path: str
    total_images: int
    images: list[ImageInfo]


class PdfImagesExtractor:
    """Extracts image information from PDF."""

    def __init__(self, pdf_path: str):
        """Initialize with PDF path."""
        self.pdf_path = os.path.abspath(pdf_path)
        self._doc: fitz.Document | None = None

    def __enter__(self) -> "PdfImagesExtractor":
        """Context manager entry."""
        self._doc = fitz.open(self.pdf_path)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit."""
        if self._doc:
            self._doc.close()

    def list_images(self) -> PdfImagesInfo:
        """Extract information about all images in PDF."""
        if not self._doc:
            raise RuntimeError("PdfImagesExtractor must be used as context manager")

        images: list[ImageInfo] = []
        image_counter = 0

        for page_num in range(len(self._doc)):
            page = self._doc[page_num]
            image_list = page.get_images(full=True)

            for img_index, img in enumerate(image_list):
                xref = img[0]

                # Get image metadata
                base_image = self._doc.extract_image(xref)
                pix = fitz.Pixmap(base_image["image"])

                # Calculate PPI (points per inch)
                # Get image position on page to calculate PPI
                img_rects = page.get_image_rects(xref)
                if img_rects:
                    rect = img_rects[0]
                    # PPI = (pixel dimension / point dimension) * 72
                    x_ppi = int((pix.width / rect.width) * 72) if rect.width > 0 else 72
                    y_ppi = int((pix.height / rect.height) * 72) if rect.height > 0 else 72
                else:
                    x_ppi = y_ppi = 72

                # Get colorspace info
                colorspace = pix.colorspace.name if pix.colorspace else "unknown"

                # Map PyMuPDF colorspace to simpler names
                cs_map = {
                    "DeviceRGB": "rgb",
                    "DeviceGray": "gray",
                    "DeviceCMYK": "cmyk",
                    "CalRGB": "rgb",
                    "CalGray": "gray",
                }
                colorspace_simple = cs_map.get(colorspace, colorspace.lower())

                # Get encoding from image extension
                encoding = base_image.get("ext", "unknown")

                image_info = ImageInfo(
                    page=page_num + 1,  # 1-indexed
                    num=image_counter,
                    width=pix.width,
                    height=pix.height,
                    colorspace=colorspace_simple,
                    comp=pix.n,
                    bpc=8,  # PyMuPDF typically returns 8-bit images
                    encoding=encoding,
                    interpolate=False,  # PyMuPDF doesn't expose this easily
                    xref=xref,
                    x_ppi=x_ppi,
                    y_ppi=y_ppi,
                    size=len(base_image["image"]),
                )
                images.append(image_info)
                image_counter += 1

                pix = None  # Clean up

        return PdfImagesInfo(
            pdf_path=self.pdf_path,
            total_images=len(images),
            images=images,
        )


def pdf_images(pdf_path: str) -> PdfImagesInfo:
    """
    Factory function to list images in a PDF.

    Args:
        pdf_path: Path to PDF file (relative or absolute)

    Returns:
        PdfImagesInfo object with image metadata
    """
    with PdfImagesExtractor(pdf_path) as extractor:
        return extractor.list_images()
