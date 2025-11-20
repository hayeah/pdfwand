# PDF to Markdown CLI Tools Design

## Overview

This design outlines the CLI tools needed to convert scanned PDFs to markdown using LLM vision capabilities. The tools provide low-level PDF manipulation primitives that a Claude agent can orchestrate to incrementally process and transcribe PDF pages.

## Architecture

```
┌─────────────────┐
│  User Request   │
│  "Transcribe    │
│   chapter X"    │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────┐
│      Agent Loop (Claude Code)       │
│  - Determine page range             │
│  - Extract pages as images          │
│  - Analyze with vision              │
│  - Detect natural stop points       │
│  - Incrementally write markdown     │
└────────┬────────────────────────────┘
         │
         │ Uses tools:
         ▼
┌─────────────────────────────────────┐
│    llmpdf2md CLI Tools              │
│  - info: PDF metadata & validation  │
│  - convert: PDF pages → images      │
└─────────────────────────────────────┘
```

## CLI Commands

### 1. `llmpdf2md info`

Get PDF metadata and determine if it's a scanned PDF.

```bash
llmpdf2md info <pdf_path> [--format json|text]
```

**Parameters:**
- `pdf_path`: Path to PDF file (absolute or relative)
- `--format`: Output format (default: `json`)

**Output (JSON format):**
```json
{
  "path": "/absolute/path/to/file.pdf",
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

**Output (text format):**
```
PDF Information:
  Path: /absolute/path/to/file.pdf
  Total Pages: 250
  Scanned PDF: Yes (no text layer detected)
  Text Coverage: 0.0%
  Page Dimensions: 612 x 792 points
```

**Logic for detecting scanned PDF:**
- Extract text from sample pages (first, middle, last)
- If text coverage < 5%, likely scanned
- If only OCR artifacts (single chars, gibberish), likely scanned
- Report confidence level

---

### 2. `llmpdf2md convert`

Extract one or more pages as images.

```bash
llmpdf2md convert <pdf_path> <page_spec> \
  [--output-dir <dir>] \
  [--format <png|jpeg>] \
  [--dpi <dpi>] \
  [--prefix <prefix>]
```

**Parameters:**
- `pdf_path`: Path to PDF file (absolute or relative)
- `page_spec`: Page specification (positional argument, required)
- `--output-dir`: Directory for output images (default: `<pdf_path>.images`)
  - Example: `book.pdf` → `book.pdf.images/`
  - Example: `/path/to/Pattern Language.pdf` → `/path/to/Pattern Language.pdf.images/`
- `--format`: Image format (default: `png`)
- `--dpi`: Resolution in DPI (default: `150`)
  - 150 DPI: Good for text, ~1200px width for letter size, ~400KB/page
  - 300 DPI: Better quality, ~2400px width, ~1.5MB/page
  - Agent can choose based on complexity
- `--prefix`: Filename prefix (default: `page`)

**Page Specification Examples:**
```bash
# Single page
llmpdf2md convert "book.pdf" 9

# Multiple pages
llmpdf2md convert "book.pdf" 9,10,11

# Range
llmpdf2md convert "book.pdf" 9-15

# Mixed
llmpdf2md convert "book.pdf" 1,3,5-10,20

# All pages
llmpdf2md convert "book.pdf" all
```

**Output (JSON):**
```json
{
  "pdf_path": "/absolute/path/to/file.pdf",
  "output_dir": "/absolute/path/to/file.pdf.images",
  "format": "png",
  "dpi": 150,
  "pages": [
    {
      "page_number": 9,
      "image_path": "/absolute/path/to/file.pdf.images/page_009.png",
      "width": 1275,
      "height": 1650,
      "file_size_bytes": 245678
    },
    {
      "page_number": 10,
      "image_path": "/absolute/path/to/file.pdf.images/page_010.png",
      "width": 1275,
      "height": 1650,
      "file_size_bytes": 238901
    }
  ]
}
```

**Path Handling:**
- All paths in output are absolute paths
- Input paths can be relative (converted to absolute internally)
- Makes it easier for agent to read images without path confusion

**Implementation Notes:**
- Use `pdf2image` or `PyMuPDF` (fitz)
- Convert all paths to absolute using `os.path.abspath()`
- Default output directory: append `.images` to the PDF path
  - `book.pdf` → `book.pdf.images/`
  - Keeps images organized by source PDF
  - Avoids conflicts when processing multiple PDFs
- Normalize page numbers (1-indexed for user, 0-indexed internally)
- Create output directory if doesn't exist
- Handle errors gracefully (page out of range, corrupted pages)
- Optimize image size:
  - PNG for text-heavy pages (lossless)
  - JPEG for photo-heavy pages (smaller)
- Return absolute paths so agent can read images reliably

---

## Markdown Output Format

### Standard Elements

```markdown
# Chapter 3: Towns

Regular paragraph text continues across pages naturally...

## Section Title

More text with **emphasis** and *italics* preserved.

### Subsection

#### Smaller heading

Regular text.
```

### Blank Pages

```markdown
---------
```

### Images and Plots

```markdown
[Fig 1.2: A diagram showing the relationship between building density
and community interaction. The x-axis represents density (buildings per
acre), while the y-axis shows social interaction frequency. The plot
reveals an optimal density range between 15-25 buildings per acre.]
```

### Mathematical Notation

```markdown
The equation for density is `$\rho = \frac{m}{V}$`, where...

For the integral, we have:

`$\int_0^\infty e^{-x^2} dx = \frac{\sqrt{\pi}}{2}$`
```

### Footnotes

```markdown
The pattern language approach^1 emphasizes...

^1 First introduced by Christopher Alexander in 1977, this method
provides a structured way to design buildings and spaces.
```

### Tables

```markdown
| Pattern | Description | Page |
|---------|-------------|------|
| 1 | Independent Regions | 12 |
| 2 | Distribution of Towns | 18 |
```

---

## Error Handling

### Scanned PDF Validation

```bash
$ llmpdf2md info "not-scanned.pdf"
Warning: This PDF appears to have a text layer (85% text coverage).
This tool is designed for scanned PDFs. Consider using a different approach.
```

### Missing Pages

```bash
$ llmpdf2md convert file.pdf 1-500
Error: PDF only has 250 pages. Page range exceeds document length.
```

### Corrupted Pages

```json
{
  "page_number": 42,
  "error": "Failed to render page",
  "image_path": null
}
```

Agent should handle gracefully:
- Skip corrupted page
- Insert placeholder: `[Page 42: Unable to extract]`
- Continue processing

---

## Implementation Dependencies

### Python Packages

```toml
[project]
dependencies = [
    "typer>=0.9.0",        # CLI framework
    "pdf2image>=1.16.0",   # PDF to image conversion
    "PyMuPDF>=1.23.0",     # fitz - PDF manipulation
    "Pillow>=10.0.0",      # Image processing
]
```

### System Dependencies

- `poppler-utils` (for pdf2image)
  - macOS: `brew install poppler`
  - Ubuntu: `apt-get install poppler-utils`
  - Windows: Download binaries

---

## Usage Examples

### Example 1: Agent extracts and processes pages iteratively

```bash
# User tells Claude agent: "Start from page 9, transcribe the chapter from book.pdf"

# Agent workflow:
# 1. Get PDF info
llmpdf2md info "book.pdf"

# 2. Extract first page (defaults to book.pdf.images/ directory)
llmpdf2md convert "book.pdf" 9
# Creates: book.pdf.images/page_009.png

# 3. Read image with vision, transcribe
# 4. Check if chapter ended (no → continue)

# 5. Extract next page
llmpdf2md convert "book.pdf" 10
# Creates: book.pdf.images/page_010.png

# 6. Continue until chapter boundary detected
```

### Example 2: Agent extracts batch of pages

```bash
# Agent might extract several pages at once for efficiency
llmpdf2md convert "book.pdf" 9-15
# Creates: book.pdf.images/page_009.png through page_015.png

# Then process each image sequentially
# Allows parallel extraction + sequential transcription
```

### Example 3: High DPI for complex pages

```bash
# Agent detects small text or diagrams, requests higher quality
llmpdf2md convert "book.pdf" 42 --dpi 300
# Creates: book.pdf.images/page_042.png at 300 DPI
```

### Example 4: User manual extraction with custom directory

```bash
# User wants to see what pages look like in a specific directory
llmpdf2md convert "book.pdf" 10-15 --format png --dpi 300 --output-dir ./review
# Creates: ./review/page_010.png through page_015.png
```

---

## Agent Workflow

The Claude agent orchestrates the transcription process:

### 1. Initialize

```bash
# Get PDF metadata
info_result = llmpdf2md info "book.pdf"

# Validate it's scanned
if not info_result["is_scanned"]:
    warn_user()

# Create output markdown file
output_file = "chapter3.md"
```

### 2. Page-by-Page Loop

```python
current_page = start_page  # e.g., 9
context_text = ""  # Accumulate transcribed text
stop_detected = False

while not stop_detected:
    # Extract page image (defaults to book.pdf.images/)
    result = llmpdf2md convert "book.pdf" current_page
    image_path = result["pages"][0]["image_path"]

    # Read image with Claude vision
    # Provide context: previous 2-3 pages, stopping condition
    transcription = transcribe_with_vision(
        image_path,
        previous_context=context_text[-2000:],
        instructions="Transcribe faithfully, detect chapter boundaries"
    )

    # Append to output file
    append_to_file(output_file, transcription["text"])

    # Update context
    context_text += transcription["text"]

    # Check stop condition
    if transcription["stop_detected"]:
        stop_detected = True
        break

    # Next page
    current_page += 1

    # Checkpoint every 20 pages
    if (current_page - start_page) % 20 == 0:
        ask_user_to_continue()
```

### 3. Finalize

```python
# Show summary
print(f"Pages processed: {start_page}-{current_page}")
print(f"Output: {output_file}")
```

---

## Design Decisions

### Why two simple commands?

- **Minimal interface**: Agent only needs info + convert
- **Flexibility**: Agent orchestrates the loop, not the CLI
- **Debuggability**: User can manually run commands
- **Simplicity**: Easier to implement and test

### Why agent loop external to CLI?

- **Claude Code is the agent**: User has direct access to full agent capabilities
- **Customization**: User can modify agent behavior without changing CLI
- **Transparency**: User sees each step of the process
- **Flexibility**: Different transcription strategies possible

### Why absolute paths?

- **Reliability**: Agent always knows exact file location
- **No ambiguity**: Works regardless of current directory
- **Tool compatibility**: Claude Code can read images without path issues

### Why DPI configurable?

- **Balance quality vs. size**:
  - 150 DPI: ~400KB per page, good for clean text
  - 300 DPI: ~1.5MB per page, better for small text/diagrams
- Agent can start at 150 DPI, request 300 DPI if text unclear

### Why detect scanned PDF?

- **User guidance**: Warn if using wrong tool
- **Optimization**: Scanned PDFs don't have text to extract
- **Expectations**: Let user know what to expect

### Why page_spec as positional argument?

- **Ergonomics**: Most common use case is specifying pages
- **Concise**: `convert book.pdf 9` vs `convert book.pdf --pages 9`
- **Natural**: Matches mental model "convert this PDF, these pages"

---

## Testing Strategy

### Unit Tests

```python
def test_convert_single_page():
    result = convert_pages("test.pdf", "1", dpi=150)
    assert result["pages"][0]["page_number"] == 1
    assert os.path.isabs(result["pages"][0]["image_path"])
    assert os.path.exists(result["pages"][0]["image_path"])

def test_detect_scanned_pdf():
    info = get_pdf_info("scanned.pdf")
    assert info["is_scanned"] == True

def test_page_range_parsing():
    pages = parse_page_spec("1,3,5-10")
    assert pages == [1, 3, 5, 6, 7, 8, 9, 10]

def test_absolute_paths():
    result = convert_pages("../book.pdf", "1")
    assert os.path.isabs(result["pdf_path"])
    assert os.path.isabs(result["output_dir"])
    assert os.path.isabs(result["pages"][0]["image_path"])
```

### Integration Tests

```python
def test_extract_and_verify():
    # Extract pages
    result = convert_pages("sample.pdf", "1-3", dpi=150)

    # Verify all images exist
    for page in result["pages"]:
        assert os.path.exists(page["image_path"])

    # Verify image dimensions reasonable
    img = Image.open(result["pages"][0]["image_path"])
    assert img.width > 1000
    assert img.height > 1000
```

### Sample Data

- Include `tests/fixtures/sample_scanned.pdf` (3-5 pages)
- Include expected output `tests/fixtures/sample_expected.md`
- Test on:
  - Clean scanned book
  - Poor quality scan
  - Mixed text/images
  - Heavy math notation

---

## Future Enhancements

### Adaptive DPI

```python
# Agent detects small text, requests higher DPI
if small_text_detected:
    re_extract_page(page_num, dpi=300)
```

### Page caching

```python
# Don't re-extract if page already processed
if page_image_exists(page_num):
    return cached_path
```

### Parallel extraction

```python
# Extract multiple pages concurrently
result = convert_pages("book.pdf", "9-15")  # Already supported!
```

### Smart chapter detection

```python
# Pre-scan TOC to find chapter boundaries
# Agent could sample pages to find structure
```

### Resume from checkpoint

```python
# Agent saves state, resumes if interrupted
# Output file already has partial transcription
# Just continue from last page number
```
