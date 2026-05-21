---
name: normalize-metadata
description: Clean up and normalize PDF metadata (title, author, etc.) by reading existing metadata, extracting info from first pages, and writing back clean values. Use when user wants to fix PDF metadata, set title/author, or clean up document info.
---

# Normalize PDF Metadata

Clean up and set proper metadata for a PDF file by reading existing content and inferring the correct values.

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

- `/path/to/Title - Author.pdf` - normalized PDF
- `/path/to/Original Book Label.backup.pdf` - backup of the original PDF
- `/path/to/Original Book Label/meta.json` - proposed metadata

Example:

```text
/Users/me/Downloads/Mind Children - Hans Moravec.pdf
/Users/me/Downloads/Mind Children by Hans Moravec.backup.pdf
/Users/me/Downloads/Mind Children by Hans Moravec/meta.json
```

## Workflow

### 1. Get Current Metadata

```bash
pdfwand metadata "book.pdf"
```

Note the current values. Often PDFs have:
- No title/author (null)
- Generic producer/creator from scanning software
- Useless dates from scan time rather than publication

### 2. Extract and Read Pages

Start with the first few pages (title page, copyright page):

```bash
pdfwand convert "book.pdf" 1-4 --dpi 150
```

Use the Read tool to view the extracted images. If the first pages don't contain the title/author (e.g., blank pages, library stamps, or decorative pages), extract more:

```bash
pdfwand convert "book.pdf" 5-8 --dpi 150
```

**Stop conditions:**
- Found clear title and author information
- Reached main content (chapters, introduction) without finding title page
- Checked ~10-15 pages without success (fall back to filename parsing)

Common locations for metadata:
- Page 1-2: Title page (often)
- Page 3-5: Copyright/publishing info
- Sometimes title page comes after a blank or decorative page

### 3. Identify Metadata from Pages

Use the Read tool to view the extracted images and identify:
- **Title**: Main book title
- **Author(s)**: Author name(s)
- **Publisher**: Publishing house (optional)
- **Subject**: Brief topic description (optional)

### 4. Parse Filename as Fallback

If the PDF content is unclear, parse the filename. Common patterns:
- `Title (Author).pdf`
- `Author - Title.pdf`
- `Title [Publisher].pdf`
- `Title (Author) (Z-Library).pdf` - ignore Z-Library suffix

### 5. Create Metadata JSON

Create `<bookRoot>/meta.json` with the proposed metadata:

```json
{
  "title": "Metallurgy in Antiquity",
  "author": "Robert James Forbes",
  "subject": "History of metallurgy",
  "keywords": null,
  "creator": null,
  "producer": null
}
```

Notes:
- Set `creator` and `producer` to `null` to clear scan software info
- Use proper capitalization for title/author
- For multiple authors: "Author One, Author Two" or "Author One; Author Two"

### 6. Confirm with User

Present the proposed metadata and ask for confirmation:

```
Proposed metadata for book.pdf:
- Title: Metallurgy in Antiquity
- Author: Robert James Forbes
- Subject: History of metallurgy

Write this metadata? (Will create backup first)
```

### 7. Write Metadata

After user confirmation:

```bash
pdfwand write metadata "book.pdf" "<bookRoot>/meta.json" --backup
```

### 8. Verify

Confirm the metadata was written:

```bash
pdfwand metadata "book.pdf"
```

## Cleanup Guidelines

When cleaning metadata, consider:

1. **Remove cruft**: Scanner software names, conversion timestamps, generic "Unknown" values
2. **Standardize authors**: Use "First Last" 
3. **Clean titles**: Remove file artifacts, standardize capitalization
4. **Add subject**: Brief description of the book's topic
5. **Keep dates**: Preserve creation/modification dates if they're meaningful

## Example Session

User provides: `Metallurgy in Antiquity (Robert James Forbes).pdf`

1. Check current metadata - likely empty or has scan software info
2. Extract pages 1-4, view title page
3. Confirm: Title = "Metallurgy in Antiquity", Author = "Robert James Forbes"
4. Create `Metallurgy in Antiquity (Robert James Forbes)/meta.json`
5. Confirm with user
6. Write with `--backup`
7. Verify the changes
