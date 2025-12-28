"""PDF outline/TOC writing functionality."""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

import fitz  # PyMuPDF

from pdfwand.common import JsonMixin


@dataclass
class OutlineEntry(JsonMixin):
    """A single entry in the PDF outline/TOC."""

    title: str
    page: int | None = None  # Content page number (uses offset)
    pdf_page: int | None = None  # Explicit PDF page (1-indexed, overrides offset)
    children: list["OutlineEntry"] = field(default_factory=list)
    offset_after: int = 0  # Additional offset to add after this entry (e.g., illustration inserts)

    def resolve_page(self, offset: int) -> int:
        """
        Resolve to actual PDF page number (1-indexed).

        If pdf_page is set, use it directly.
        Otherwise, apply offset to content page number.
        """
        if self.pdf_page is not None:
            return self.pdf_page
        if self.page is not None:
            return self.page + offset
        raise ValueError(f"Entry '{self.title}' has neither 'page' nor 'pdf_page'")


@dataclass
class OutlineSpec(JsonMixin):
    """Specification for a PDF outline/TOC."""

    entries: list[OutlineEntry] = field(default_factory=list)
    page_offset: int = 0  # Added to 'page' values to get PDF page number
    title: str | None = None  # Optional document title


def parse_outline_json(json_path: str) -> OutlineSpec:
    """
    Parse outline specification from JSON file.

    Args:
        json_path: Path to JSON file

    Returns:
        OutlineSpec object
    """
    with open(json_path) as f:
        data = json.load(f)

    return _parse_outline_spec(data)


def _parse_outline_spec(data: dict) -> OutlineSpec:
    """Parse outline spec from dict."""
    entries = [_parse_entry(e) for e in data.get("entries", [])]
    return OutlineSpec(
        entries=entries,
        page_offset=data.get("page_offset", 0),
        title=data.get("title"),
    )


def _parse_entry(data: dict) -> OutlineEntry:
    """Recursively parse an outline entry."""
    children = [_parse_entry(c) for c in data.get("children", [])]
    return OutlineEntry(
        title=data["title"],
        page=data.get("page"),
        pdf_page=data.get("pdf_page"),
        children=children,
        offset_after=data.get("offset_after", 0),
    )


def _flatten_entries(
    entries: list[OutlineEntry],
    offset: int,
    level: int = 1,
) -> tuple[list[list], int]:
    """
    Flatten hierarchical entries to PyMuPDF TOC format.

    PyMuPDF expects: [[level, title, page], ...]
    where level is 1-based depth and page is 1-indexed.

    Returns:
        Tuple of (flattened TOC list, final cumulative offset)
    """
    result = []
    cumulative_offset = offset
    for entry in entries:
        pdf_page = entry.resolve_page(cumulative_offset)
        result.append([level, entry.title, pdf_page])
        if entry.children:
            child_result, cumulative_offset = _flatten_entries(
                entry.children, cumulative_offset, level + 1
            )
            result.extend(child_result)
        # Add offset_after for this entry (e.g., illustration inserts)
        cumulative_offset += entry.offset_after
    return result, cumulative_offset


@dataclass
class OutlineResult(JsonMixin):
    """Result of writing an outline to a PDF."""

    input_path: str
    output_path: str
    entries_added: int


def write_outline(
    pdf_path: str,
    outline_spec: OutlineSpec,
    output_path: str | None = None,
    backup: bool = True,
) -> OutlineResult:
    """
    Write outline/TOC to a PDF file.

    Args:
        pdf_path: Path to input PDF
        outline_spec: Outline specification
        output_path: Path for output PDF (default: replaces input file)
        backup: If True and output_path is None, create backup at <input>.backup.pdf

    Returns:
        OutlineResult with paths and count
    """
    import shutil
    import tempfile

    pdf_path = os.path.abspath(pdf_path)
    replacing_original = output_path is None

    # Default output path: replace input file
    if replacing_original:
        # Create backup if requested
        if backup:
            stem = Path(pdf_path).stem
            parent = Path(pdf_path).parent
            backup_path = str(parent / f"{stem}.backup.pdf")
            shutil.copy2(pdf_path, backup_path)
        output_path = pdf_path
    else:
        output_path = os.path.abspath(output_path)

    # Build TOC in PyMuPDF format
    toc, _ = _flatten_entries(outline_spec.entries, outline_spec.page_offset)

    # Write to PDF
    # PyMuPDF can't do incremental saves with TOC changes, so when replacing
    # the original file, save to a temp file first then move it
    with fitz.open(pdf_path) as doc:
        doc.set_toc(toc)
        if replacing_original:
            with tempfile.NamedTemporaryFile(
                delete=False, suffix=".pdf", dir=Path(pdf_path).parent
            ) as tmp:
                tmp_path = tmp.name
            doc.save(tmp_path)
            shutil.move(tmp_path, output_path)
        else:
            doc.save(output_path)

    return OutlineResult(
        input_path=pdf_path,
        output_path=output_path,
        entries_added=len(toc),
    )


def write_outline_from_json(
    pdf_path: str,
    json_path: str,
    output_path: str | None = None,
    backup: bool = True,
) -> OutlineResult:
    """
    Write outline to PDF from JSON specification file.

    Args:
        pdf_path: Path to input PDF
        json_path: Path to JSON outline specification
        output_path: Path for output PDF (default: replaces input file)
        backup: If True and output_path is None, create backup at <input>.backup.pdf

    Returns:
        OutlineResult with paths and count
    """
    spec = parse_outline_json(json_path)
    return write_outline(pdf_path, spec, output_path, backup)


def _build_hierarchy(toc: list[list]) -> list[OutlineEntry]:
    """
    Build hierarchical OutlineEntry list from flat PyMuPDF TOC.

    PyMuPDF TOC format: [[level, title, page], ...]
    """
    if not toc:
        return []

    result: list[OutlineEntry] = []
    stack: list[tuple[int, OutlineEntry]] = []  # (level, entry)

    for level, title, page in toc:
        entry = OutlineEntry(title=title, pdf_page=page)

        # Pop stack until we find parent level
        while stack and stack[-1][0] >= level:
            stack.pop()

        if stack:
            # Add as child of parent
            stack[-1][1].children.append(entry)
        else:
            # Top-level entry
            result.append(entry)

        stack.append((level, entry))

    return result


@dataclass
class ReadOutlineResult(JsonMixin):
    """Result of reading an outline from a PDF."""

    path: str
    total_entries: int
    outline: OutlineSpec


def read_outline(pdf_path: str) -> ReadOutlineResult:
    """
    Read the existing outline/TOC from a PDF file.

    Args:
        pdf_path: Path to PDF file

    Returns:
        ReadOutlineResult with the outline specification
    """
    abs_path = os.path.abspath(pdf_path)

    with fitz.open(abs_path) as doc:
        toc = doc.get_toc()

    entries = _build_hierarchy(toc)
    spec = OutlineSpec(entries=entries, page_offset=0)

    return ReadOutlineResult(
        path=abs_path,
        total_entries=len(toc),
        outline=spec,
    )
