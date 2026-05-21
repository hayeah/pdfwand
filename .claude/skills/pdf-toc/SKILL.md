---
name: pdf-toc
description: Add table of contents (bookmarks/outline) to a PDF file. Use when user wants to create PDF bookmarks, add TOC, or add outline to a PDF. Works by extracting TOC pages as images, reading them with vision, and generating a JSON specification.
---

# PDF TOC Creator

Add a table of contents (bookmarks/outline) to a PDF file by reading existing TOC pages.

## File Conventions

Given an input PDF:

```text
/path/to/Title - Author.pdf
```

Use a sibling folder named from the original book label as `bookRoot`:

```text
/path/to/Original Book Label/
```

Keep the normalized PDF and backup beside `bookRoot`, and put sidecars inside `bookRoot`:

- `/path/to/Title - Author.pdf` - normalized PDF with bookmarks
- `/path/to/Original Book Label.backup.pdf` - backup of original PDF
- `/path/to/Original Book Label/toc.json` - TOC specification

Example:

```text
/Users/me/Downloads/Mind Children - Hans Moravec.pdf
/Users/me/Downloads/Mind Children by Hans Moravec.backup.pdf
/Users/me/Downloads/Mind Children by Hans Moravec/toc.json
```

**Important**: `pdfwand write toc` automatically creates a backup before modifying the original PDF unless `--no-backup` is passed. If a metadata-normalization backup already exists and points to the original file, use `--no-backup` for the TOC write so the original backup is not overwritten.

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

Create `<bookRoot>/toc.json` following the format in [JSON_FORMAT.md](JSON_FORMAT.md).

Key points:
- Use `page_offset` for the global offset
- Use `page` for content page numbers (offset will be applied)
- Use `pdf_page` for front matter (explicit PDF page, no offset)
- Include an entry for the Contents/TOC itself
- Use `children` for subsections (creates hierarchy)

### 6. Generate PDF with TOC

```bash
pdfwand write toc "book.pdf" "<bookRoot>/toc.json"
```

This modifies `book.pdf` in place and creates `book.backup.pdf` automatically unless `--no-backup` is used.

### 7. Verify

```bash
pdfwand toc "book.pdf"
```

This outputs the TOC as JSON, which can be used to verify the structure.

## Adjusting for Illustration Inserts (Optional)

Some books have unnumbered illustration pages inserted between chapters. These cause later TOC entries to point to wrong pages. **Only adjust if the user reports inaccurate bookmarks.**

### Symptoms

User reports: "Chapter X bookmark goes to the wrong page" or "later chapters are off by N pages"

### Diagnosis

1. Check a reported chapter's actual PDF page vs. expected:
   ```bash
   pdfwand convert "book.pdf" <expected-page> --dpi 150
   ```
2. If the content shown doesn't match, illustration inserts shifted the pages

### Fix with `offset_after`

Add `offset_after` to entries that precede illustration inserts:

```json
{"title": "Chapter 1", "page": 1, "offset_after": 6},
{"title": "Chapter 2", "page": 50},
```

This adds 6 to the cumulative offset after Chapter 1, so Chapter 2 and all following entries are shifted by 6 additional pages.

### Finding Insert Locations

1. Identify which chapter bookmark is first to be wrong
2. The inserts are between the previous chapter and this one
3. Calculate: `offset_after = actual_pdf_page - expected_pdf_page`
4. Add `offset_after` to the entry **before** the affected chapter

Multiple insert locations require multiple `offset_after` values on different entries.
