---
name: pdf-toc
description: Add table of contents (bookmarks/outline) to a PDF file. Use when user wants to create PDF bookmarks, add TOC, or add outline to a PDF. Works by extracting TOC pages as images, reading them with vision, and generating a JSON specification.
---

# PDF TOC Creator

Add a table of contents (bookmarks/outline) to a PDF file by reading existing TOC pages.

## File Conventions

Given an input file `book.pdf`:
- `book.backup.pdf` - backup of original PDF (created before modification)
- `book.pdf` - output PDF with bookmarks (original file is modified in place)
- `book.toc.json` - TOC specification (created during workflow)

**Important**: The `create-toc` command automatically creates a backup before modifying the original PDF. Use `--no-backup` to disable.

## Workflow

### 1. Get PDF Info

```bash
pdfwand info "book.pdf"
```

### 2. Find and Convert TOC Pages

Ask the user which pages contain the table of contents, or look at the first few pages:

```bash
pdfwand convert "book.pdf" 3,4 --dpi 150
```

### 3. Read TOC Images

Use the Read tool to view the extracted images and understand the TOC structure.

### 4. Determine Page Offset

Compare the page numbers shown in the TOC to actual PDF page numbers:
- Find a chapter that starts on content page 1
- Check which PDF page it actually appears on
- `offset = pdf_page - content_page`

Example: If Chapter 1 (page 1) is on PDF page 9, then `offset = 8`.

### 5. Create TOC JSON

Create `<input>.toc.json` following the format in [JSON_FORMAT.md](JSON_FORMAT.md).

Key points:
- Use `page_offset` for the global offset
- Use `page` for content page numbers (offset will be applied)
- Use `pdf_page` for front matter (explicit PDF page, no offset)
- Include an entry for the Contents/TOC itself
- Use `children` for subsections (creates hierarchy)

### 6. Generate PDF with TOC

```bash
pdfwand write toc "book.pdf" "book.toc.json"
```

This modifies `book.pdf` in place and creates `book.backup.pdf` automatically.

### 7. Verify

```bash
pdfwand toc "book.pdf"
```

This outputs the TOC as JSON, which can be used to verify the structure.
