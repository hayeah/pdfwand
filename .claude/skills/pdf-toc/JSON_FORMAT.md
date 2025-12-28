# TOC JSON Format

## Schema

```json
{
  "title": "Optional document title",
  "page_offset": 8,
  "entries": [
    {
      "title": "Entry title",
      "page": 1,
      "pdf_page": null,
      "children": []
    }
  ]
}
```

## Fields

### Root Level

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `title` | string | No | Document title (informational only) |
| `page_offset` | int | No | Added to `page` values to get PDF page number. Default: 0 |
| `entries` | array | Yes | List of TOC entries |

### Entry Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `title` | string | Yes | Bookmark title as shown in PDF viewer |
| `page` | int | No* | Content page number (uses offset) |
| `pdf_page` | int | No* | Explicit PDF page number (1-indexed, ignores offset) |
| `children` | array | No | Nested entries for subsections |
| `offset_after` | int | No | Additional pages to add to offset after this entry (default: 0) |

*Either `page` or `pdf_page` must be provided.

## Page Number Resolution

For each entry:
1. If `pdf_page` is set, use it directly
2. Otherwise, calculate: `pdf_page = page + cumulative_offset`

The cumulative offset starts at `page_offset` and increases as entries with `offset_after` are processed.

### Cumulative Offset

The offset accumulates as the TOC is processed sequentially:
1. Start with `cumulative_offset = page_offset`
2. For each entry, resolve page using current cumulative offset
3. After processing entry (and its children), add `offset_after` to cumulative offset

This handles books with illustration inserts or other unnumbered pages that appear between chapters.

## Example

```json
{
  "title": "Introduction to Probability",
  "page_offset": 8,
  "entries": [
    {"title": "Contents", "pdf_page": 3},
    {"title": "Preface", "pdf_page": 5},
    {
      "title": "1 Discrete Probability Distributions",
      "page": 1,
      "children": [
        {"title": "1.1 Simulation of Discrete Probabilities", "page": 1},
        {"title": "1.2 Discrete Probability Distributions", "page": 18}
      ]
    },
    {
      "title": "2 Continuous Probability Densities",
      "page": 41,
      "children": [
        {"title": "2.1 Simulation of Continuous Probabilities", "page": 41},
        {"title": "2.2 Continuous Density Functions", "page": 55}
      ]
    },
    {"title": "Appendices", "page": 499},
    {"title": "Index", "page": 503}
  ]
}
```

## Tips

### Front Matter
Use `pdf_page` for front matter entries (Contents, Preface) since they use roman numerals that don't follow the main offset.

### TOC Entry
Always include an entry for the table of contents itself:
```json
{"title": "Contents", "pdf_page": 3}
```

### Hierarchy
Use `children` to create nested bookmarks:
- Level 1: Chapters
- Level 2: Sections
- Level 3: Subsections (if needed)

### Finding the Offset
1. Look at the TOC for "Chapter 1" or first main content
2. Note the page number shown (e.g., "1")
3. Find that chapter in the PDF and note the PDF page (e.g., page 9)
4. Offset = PDF page - content page = 9 - 1 = 8
