---
name: pdf2md
description: Convert an owned PDF book, especially a scanned PDF, into readable Markdown using pdfwand, normalized PDF metadata/TOC sidecars, per-book folder conventions, page images, chunked transcription, and final chunk concatenation.
---

# PDF to Markdown

Use this skill when the user wants to convert an owned PDF book into Markdown for reading, annotation, or study.

## Folder Convention

Given a PDF path:

```text
/path/to/Title - Author.pdf
```

Use a sibling folder as `bookRoot`:

```text
/path/to/Title - Author/
```

Move or create all artifacts inside `bookRoot`:

- Normalized PDF: `<bookRoot>/Title - Author.pdf`
- Backup PDF: `<bookRoot>/<original-name>.backup.pdf`
- Metadata JSON: `<bookRoot>/<original-name>.meta.json`
- TOC JSON: `<bookRoot>/<original-name>.toc.json`
- Page images: `<bookRoot>/images/<chapter-slug>/page_###.png`
- Markdown output: `<bookRoot>/<index> - <file-safe-title>.md`
- Long-chapter chunks: `<bookRoot>/<index> - <file-safe-title>__<chunkNumber>.md`

If the repo has an `outputs/` convention and the user wants repo-local output, use:

```text
outputs/Title - Author/
```

Otherwise, put `bookRoot` beside the input PDF.

## Normalize First

Before conversion, normalize the PDF:

- Clean metadata: title, author, subject, keywords, creator, producer.
- Add or verify bookmarks/TOC.
- Rename the PDF as `Title - Author.pdf`.
- Move the normalized PDF, backup, `.toc.json`, and `.meta.json` into `bookRoot`.

Prefer existing project commands and skills:

```bash
pdfwand metadata "<pdf>"
pdfwand toc "<pdf>"
pdfwand write metadata "<pdf>" "<meta.json>" --backup
pdfwand write toc "<pdf>" "<toc.json>"
```

Use the TOC JSON as the source of truth for Markdown filenames, section titles, and page ranges.

## Chapter Selection

For a requested chapter or section:

- Find the entry in `<bookRoot>/*.toc.json`.
- Use its bookmark page as the start PDF page.
- Use the next same-level TOC entry as the stop boundary.
- Convert pages up to, but not including, the next section's start page.
- If the TOC has content page numbers plus `page_offset`, resolve to actual PDF pages before extracting images.

Filename format:

```text
<bookRoot>/<index> - <file-safe-title>.md
```

Examples:

```text
03 - Prologue.md
04 - Mind in Motion.md
```

Use a stable numeric index from the TOC order. Keep titles readable; remove or replace filename-unsafe characters such as `/`, `:`, and `\`.

## Image Extraction

Use `pdfwand convert` to dump page images for the range being converted:

```bash
pdfwand convert "<bookRoot>/Title - Author.pdf" 13-17 --dpi 180 --output-dir "<bookRoot>/images/prologue"
```

If the PDF has a reliable text layer, use it to draft the Markdown, but still spot-check the extracted page images for:

- OCR errors
- Drop caps and headings
- Images, charts, tables, captions, and footnotes
- Chapter boundaries

For image-only scanned PDFs, transcribe from the page images.

## Chunking Long Sections

If a section is longer than about 10 pages:

- Process at most 10 pages per chunk.
- Read those page images.
- Write those pages in one pass to:

```text
<bookRoot>/<index> - <file-safe-title>__<chunkNumber>.md
```

Use two-digit chunk numbers when useful:

```text
04 - Mind in Motion__01.md
04 - Mind in Motion__02.md
```

Continue until the section is complete.

## Concatenating Chunks

After chunking, concatenate chunk files into the final chapter file without adding extra newlines between chunks. This lets a paragraph continue across a chunk boundary. If a chunk should start a new paragraph, make that newline explicit at the start of the chunk.

Use a small Python concat script or one-off command:

```bash
uv run python - <<'PY'
from pathlib import Path

out = Path("04 - Mind in Motion.md")
chunks = sorted(Path(".").glob("04 - Mind in Motion__*.md"))
with out.open("w", encoding="utf-8") as dst:
    for chunk in chunks:
        dst.write(chunk.read_text(encoding="utf-8"))
PY
```

Do not use plain `cat` when chunk boundaries may split paragraphs.

## Markdown Rules

Write clean, readable Markdown, preserving the original structure without page furniture.

- Remove running headers and page numbers.
- Use Markdown headings for chapters and sections.
- Join words split by line wrapping or page breaks.
- Preserve emphasis when visible and useful.
- For math, use Obsidian-compatible MathJax/LaTeX:
  - Inline: `$...$`
  - Block: `$$...$$`
- For images, write a concise textual description in context. Preserve figure labels if present.
- For charts and tables:
  - Mention the source page number.
  - Summarize what the data shows.
  - Use a Markdown table only when the table is readable enough to transcribe accurately.
- For footnotes, place them near the referenced text. If a footnote crosses a page boundary, inspect the next page before writing it.
- Do not insert artificial page-break markers unless the page boundary is semantically important.

## Quality Check

Before finishing:

- Verify the output file path and chapter range.
- Spot-check the first page, last page, and any pages with figures/tables.
- Search for common OCR artifacts: broken hyphenation, `Hfe` for `life`, stray running headers, repeated page numbers.
- Confirm `bookRoot` contains the normalized PDF, backup, TOC JSON, metadata JSON, images, and Markdown.
