# pdfwand Repository Map

## Tooling

- **Python package** with `typer` CLI
- **PyMuPDF (`fitz`)** for PDF operations
- **PIL/Pillow** for image processing
- **pytest** for testing

Run CLI: `python -m pdfwand` or install and use `pdfwand`

---

## CLI Commands

### PDF Analysis

**Source:** `pdf_info.py`, `pdf_metadata.py`, `pdf_images.py`

- `pdfwand info <pdf>` — Detect if scanned, text coverage, dimensions
- `pdfwand metadata <pdf>` — Title, author, dates, creator, producer
- `pdfwand images <pdf>` — List embedded images with dimensions, encoding, PPI

### PDF Conversion

**Source:** `pdf_convert.py`, `pdf_text.py`

- `pdfwand convert <pdf> <pages> [--output-dir] [--dpi] [--format png|jpeg]` — Extract pages as images

Page spec: `1`, `1,3,5`, `1-5`, `all`

### PDF Modification

**Source:** `pdf_outline.py`, `pdf_metadata.py`

- `pdfwand toc <pdf>` — Get existing TOC/outline as JSON
- `pdfwand write toc <pdf> <toc.json> [-o output.pdf]` — Add bookmarks/outline from JSON spec
- `pdfwand write metadata <pdf> <metadata.json> [--backup]` — Write metadata from JSON

TOC JSON format:
```json
{
  "page_offset": 10,
  "entries": [
    {"title": "Chapter 1", "page": 1, "children": [...]}
  ]
}
```
- `page` + `page_offset` = actual PDF page
- Use `pdf_page` to specify absolute page number

Metadata JSON format:
```json
{
  "title": "Book Title",
  "author": "Author Name",
  "subject": "Subject",
  "keywords": "keyword1, keyword2",
  "creator": "Creator app",
  "producer": "Producer app"
}
```
All fields are optional.

---

## Module Structure

All extractors use context manager pattern: `with Extractor(path) as e: ...`

**common.py**
- `JsonMixin` — `to_dict()` / `to_json()` for dataclasses

**pdf_info.py**
- `PdfInfoExtractor`, `PdfInfo` — Scanned detection, text coverage

**pdf_metadata.py**
- `PdfMetadata` — Document metadata extraction

**pdf_images.py**
- `PdfImagesExtractor`, `ImageInfo` — Embedded image listing

**pdf_convert.py**
- `PdfConverter`, `PageSpecParser` — Page-to-image rendering

**pdf_text.py**
- `PdfTextExtractor`, `PageText` — Text layer extraction

**pdf_outline.py**
- `OutlineSpec`, `OutlineEntry` — TOC/bookmark writing

**cli.py**
- `app` (typer) — CLI entry point

---

## Tests

Run: `pytest src/pdfwand/`

Test data: `src/pdfwand/testdata/Alice in Wonderland.pdf`
