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

                # Get image object directly from xref (fast - no image data extraction)
                img_obj = self._doc.xref_object(xref)

                # Parse width and height from object string
                width = self._doc.xref_get_key(xref, "Width")
                height = self._doc.xref_get_key(xref, "Height")
                width = int(width[1]) if width[0] == "int" else 0
                height = int(height[1]) if height[0] == "int" else 0

                # Get colorspace
                cs = self._doc.xref_get_key(xref, "ColorSpace")
                cs_name = cs[1] if cs[0] == "name" else ""
                cs_map = {
                    "/DeviceRGB": "rgb",
                    "/DeviceGray": "gray",
                    "/DeviceCMYK": "cmyk",
                    "/CalRGB": "rgb",
                    "/CalGray": "gray",
                }
                colorspace = cs_map.get(cs_name, cs_name.lstrip("/").lower() if cs_name else "unknown")

                # Get bits per component
                bpc_val = self._doc.xref_get_key(xref, "BitsPerComponent")
                bpc = int(bpc_val[1]) if bpc_val[0] == "int" else 8

                # Determine number of components
                if "rgb" in colorspace.lower():
                    comp = 3
                elif "gray" in colorspace.lower():
                    comp = 1
                elif "cmyk" in colorspace.lower():
                    comp = 4
                else:
                    comp = 3  # default

                # Get filter (encoding)
                filter_val = self._doc.xref_get_key(xref, "Filter")
                filter_name = filter_val[1] if filter_val[0] == "name" else ""
                filter_map = {
                    "/DCTDecode": "jpeg",
                    "/FlateDecode": "png",
                    "/JPXDecode": "jp2",
                    "/JBIG2Decode": "jbig2",
                }
                encoding = filter_map.get(filter_name, filter_name.lstrip("/").lower() if filter_name else "unknown")

                # Get stream length (compressed size)
                length_val = self._doc.xref_get_key(xref, "Length")
                size = int(length_val[1]) if length_val[0] == "int" else 0

                # Calculate PPI (points per inch)
                img_rects = page.get_image_rects(xref)
                if img_rects and width > 0 and height > 0:
                    rect = img_rects[0]
                    # PPI = (pixel dimension / point dimension) * 72
                    x_ppi = int((width / rect.width) * 72) if rect.width > 0 else 72
                    y_ppi = int((height / rect.height) * 72) if rect.height > 0 else 72
                else:
                    x_ppi = y_ppi = 72

                image_info = ImageInfo(
                    page=page_num + 1,  # 1-indexed
                    num=image_counter,
                    width=width,
                    height=height,
                    colorspace=colorspace,
                    comp=comp,
                    bpc=bpc,
                    encoding=encoding,
                    interpolate=False,  # PyMuPDF doesn't expose this easily
                    xref=xref,
                    x_ppi=x_ppi,
                    y_ppi=y_ppi,
                    size=size,
                )
                images.append(image_info)
                image_counter += 1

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
