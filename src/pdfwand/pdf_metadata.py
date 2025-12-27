"""PDF document metadata extraction and writing."""

import json
import os
import shutil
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


@dataclass
class WriteMetadataResult(JsonMixin):
    """Result of writing metadata to a PDF."""

    path: str
    backup_path: str | None
    fields_updated: list[str]


def write_metadata(
    pdf_path: str,
    metadata_json_path: str,
    backup: bool = False,
) -> WriteMetadataResult:
    """
    Write metadata to a PDF file.

    Args:
        pdf_path: Path to PDF file
        metadata_json_path: Path to JSON file with metadata to write
        backup: If True, create a backup copy before modifying

    Returns:
        WriteMetadataResult with details of the operation
    """
    abs_path = os.path.abspath(pdf_path)
    abs_json_path = os.path.abspath(metadata_json_path)

    # Read metadata JSON
    with open(abs_json_path, "r", encoding="utf-8") as f:
        new_metadata = json.load(f)

    # Create backup if requested
    backup_path = None
    if backup:
        base, ext = os.path.splitext(abs_path)
        backup_path = f"{base}.backup{ext}"
        shutil.copy2(abs_path, backup_path)

    # Map of JSON keys to PyMuPDF metadata keys
    key_mapping = {
        "title": "title",
        "author": "author",
        "subject": "subject",
        "keywords": "keywords",
        "creator": "creator",
        "producer": "producer",
    }

    fields_updated = []

    with fitz.open(abs_path) as doc:
        # Get existing metadata
        current_meta = doc.metadata

        # Update with new values
        for json_key, fitz_key in key_mapping.items():
            if json_key in new_metadata:
                current_meta[fitz_key] = new_metadata[json_key] or ""
                fields_updated.append(json_key)

        # Set the metadata
        doc.set_metadata(current_meta)

        # Save incrementally
        doc.saveIncr()

    return WriteMetadataResult(
        path=abs_path,
        backup_path=backup_path,
        fields_updated=fields_updated,
    )
