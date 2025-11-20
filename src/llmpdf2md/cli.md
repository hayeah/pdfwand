# llmpdf2md CLI Documentation

Command-line tool for converting scanned PDFs to Markdown using LLM vision capabilities.

## Installation

```bash
# Install dependencies
uv sync

# Or with pip
pip install -e .
```

### System Dependencies

The tool requires poppler for PDF processing:

- **macOS**: `brew install poppler`
- **Ubuntu/Debian**: `apt-get install poppler-utils`
- **Windows**: Download binaries from [poppler website](https://github.com/oschwartz10612/poppler-windows/releases/)

## Commands

### `llmpdf2md info`

Get PDF metadata and determine if it's a scanned PDF.

```bash
llmpdf2md info <pdf_path> [--format json|text]
```

**Arguments:**
- `pdf_path`: Path to PDF file (required)

**Options:**
- `--format`: Output format, either `json` or `text` (default: `json`)

**Example - JSON output:**

```bash
llmpdf2md info "book.pdf"
```

```json
{
  "path": "/absolute/path/to/book.pdf",
  "total_pages": 250,
  "is_scanned": true,
  "has_text_layer": false,
  "text_coverage_percent": 0.0,
  "page_dimensions": {
    "width": 612,
    "height": 792,
    "unit": "points"
  },
  "detection_method": "no_text_found"
}
```

**Example - Text output:**

```bash
llmpdf2md info "book.pdf" --format text
```

```
PDF Information:
  Path: /absolute/path/to/book.pdf
  Total Pages: 250
  Scanned PDF: Yes (no text layer detected)
  Text Coverage: 0.0%
  Page Dimensions: 612 x 792 points
```

**Detection Methods:**

The tool uses several methods to detect scanned PDFs:
- `no_text_found`: No text content detected in sample pages
- `low_text_coverage`: Less than 5% of pages contain text
- `ocr_artifacts`: Only OCR artifacts (single chars, gibberish) found
- `has_text_layer`: PDF has substantial text content

**Warning for PDFs with text:**

If the PDF has a text layer (>50% coverage), you'll see:

```
Warning: This PDF appears to have a text layer (85% text coverage).
This tool is designed for scanned PDFs. Consider using a different approach.
```

---

### `llmpdf2md convert`

Extract PDF pages as images for LLM vision processing.

```bash
llmpdf2md convert <pdf_path> <page_spec> [options]
```

**Arguments:**
- `pdf_path`: Path to PDF file (required)
- `page_spec`: Pages to extract (required) - see examples below

**Options:**
- `--output-dir <dir>`: Output directory (default: `<pdf_path>.images`)
- `--format <png|jpeg>`: Image format (default: `png`)
- `--dpi <dpi>`: Resolution in DPI (default: `150`)
- `--prefix <prefix>`: Filename prefix (default: `page`)

**Page Specification:**

The `page_spec` argument accepts:

| Format | Description | Example |
|--------|-------------|---------|
| `N` | Single page | `9` |
| `N,M,...` | Multiple pages | `9,10,11` |
| `N-M` | Page range | `9-15` |
| `N,M-P,Q` | Mixed | `1,3,5-10,20` |
| `all` | All pages | `all` |

**Examples:**

```bash
# Extract single page
llmpdf2md convert "book.pdf" 9

# Extract multiple specific pages
llmpdf2md convert "book.pdf" 9,10,11

# Extract page range
llmpdf2md convert "book.pdf" 9-15

# Extract mixed specification
llmpdf2md convert "book.pdf" 1,3,5-10,20

# Extract all pages
llmpdf2md convert "book.pdf" all

# High DPI for complex pages with small text
llmpdf2md convert "book.pdf" 42 --dpi 300

# JPEG format for photo-heavy pages
llmpdf2md convert "book.pdf" 10-20 --format jpeg

# Custom output directory
llmpdf2md convert "book.pdf" 10-15 --output-dir ./my-images

# Custom filename prefix
llmpdf2md convert "book.pdf" 1-5 --prefix chapter1
```

**Output:**

```json
{
  "pdf_path": "/absolute/path/to/book.pdf",
  "output_dir": "/absolute/path/to/book.pdf.images",
  "format": "png",
  "dpi": 150,
  "pages": [
    {
      "page_number": 9,
      "image_path": "/absolute/path/to/book.pdf.images/page_009.png",
      "width": 1275,
      "height": 1650,
      "file_size_bytes": 245678
    },
    {
      "page_number": 10,
      "image_path": "/absolute/path/to/book.pdf.images/page_010.png",
      "width": 1275,
      "height": 1650,
      "file_size_bytes": 238901
    }
  ]
}
```

**DPI Settings:**

Choose DPI based on content quality:

| DPI | Image Width | File Size | Use Case |
|-----|-------------|-----------|----------|
| 150 | ~1200px | ~400KB/page | Clean text, standard scans |
| 300 | ~2400px | ~1.5MB/page | Small text, diagrams, detailed content |

**Default Output Directory:**

Images are saved to `<pdf_path>.images/` by default:

```
book.pdf → book.pdf.images/
  ├── page_009.png
  ├── page_010.png
  └── page_011.png
```

This keeps images organized by source PDF.

---

## Error Handling

### File Not Found

```bash
$ llmpdf2md info "missing.pdf"
Error: [Errno 2] No such file or directory: 'missing.pdf'
```

### Invalid Page Specification

```bash
$ llmpdf2md convert "book.pdf" abc
Error: Invalid page number: abc
```

### Pages Out of Range

```bash
$ llmpdf2md convert "book.pdf" 1-500
# If PDF only has 250 pages:
Error: Page range 1-500 exceeds document length (250 pages)
```

### Corrupted Pages

If a page fails to render:

```json
{
  "pages": [
    {
      "page_number": 42,
      "image_path": null,
      "width": 0,
      "height": 0,
      "file_size_bytes": 0,
      "error": "Failed to render page"
    }
  ]
}
```

The command exits with code 1, but other pages are still extracted.

---

## Path Handling

All output paths are absolute:

```bash
# Input: relative path
llmpdf2md convert "../book.pdf" 1

# Output: absolute paths
{
  "pdf_path": "/Users/you/Documents/book.pdf",
  "output_dir": "/Users/you/Documents/book.pdf.images",
  "pages": [
    {
      "image_path": "/Users/you/Documents/book.pdf.images/page_001.png"
    }
  ]
}
```

This ensures Claude Code can read images reliably regardless of current directory.

---

## Usage with Claude Code

This tool is designed to work with Claude Code for iterative transcription:

```bash
# 1. Get PDF info
llmpdf2md info "Pattern Language.pdf"

# 2. Extract pages as needed
llmpdf2md convert "Pattern Language.pdf" 9

# 3. Claude Code reads the image and transcribes
# (using Read tool on the image_path from output)

# 4. Continue with next pages
llmpdf2md convert "Pattern Language.pdf" 10-15
```

Claude Code orchestrates the loop:
- Extracts pages incrementally
- Analyzes with vision
- Detects natural stopping points
- Writes markdown output

---

## Version

```bash
llmpdf2md --version
```

---

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Error (invalid input, pages failed, etc.) |
| 2 | Invalid command usage |
