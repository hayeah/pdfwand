Scanned PDF to markdown agent

* Goal

  * Take a scanned PDF and produce a reasonable markdown text facsimile.
  * Use an LLM with multimodal vision as the "OCR" engine, instead of traditional OCR techniques.
  * Explore using Claude Code plus custom tools to drive this workflow.

* High-level behavior

  * User specifies a starting page in a PDF and a stopping condition in natural language.

    * Examples:

      * "Start from page 9, transcribe the chapter."
      * "Start from page 42, transcribe this section."
  * The agent keeps reading page by page until it reaches a "natural stop".

    * End of a chapter.
    * End of a section.
    * Or another user-specified stopping condition.
  * The agent can decide to stop early and ask the user whether to continue if the output gets very long.

* Tooling and inputs

  * The agent works with a tool that extracts scanned bitmap pages from the PDF.

    * Typically processes the file page by page.
    * Aims to be as faithful as possible to the original content when transcribing to text.
  * When processing a particular page, the agent receives:

    * The previously transcribed text as context.
    * Some notion of the larger context:

      * Are we in a chapter?
      * Roughly where should we stop?

* Page-level behavior

  * If a page appears blank:

    * Output a single line containing `---------` to indicate a blank page.
  * Handle page breaks naturally:

    * If the previous page ends in the middle of a paragraph, continue that paragraph on the next page.
  * Use repeated page decorations (page numbers, running chapter headers) only as hints for context.

    * Do not include them in the final markdown output.

* Output format rules

  * Output is in markdown.
  * Images and plots:

    * Provide a reasonable text description of what the image or plot illustrates, in the context of surrounding content.
    * If the original source has a label (for example, "fig 1.2"), preserve that label in the description.
  * Mathematical notation:

    * Use markdown LaTeX with `$` for inline math.

      * Example: `$1 + 1 = 2$`
  * Structure:

    * Use headings where appropriate to reflect the structure of chapters, sections, and subsections.
  * Footnotes:

    * Inline footnotes close to where they appear in the text.
    * If a footnote clearly spans multiple pages, fetch the next page to finish reading the footnote before emitting it.
  * Page breaks:

    * Do not insert artificial markers for page breaks unless semantically important.
    * Focus on producing a continuous, readable text flow.

* Stopping conditions and chapter/section detection

  * The agent should:

    * Infer or guess which chapter or section the user is referring to from the starting page and surrounding structure.
    * Decide when it has reached the end of that chapter or section, based on headings, layout, and patterns in the text.
    * Stop at a "natural place" if the chapter is unusually long, and optionally ask the user whether to continue.
  * Possible optimization:

    * Use a binary-search-like strategy over pages to locate the approximate end of a chapter, then refine around that point.

* Example user prompt

  * A prompt might look like:

    ```text
    start from page 9, transcribe the chapter

    /Users/me/Downloads/A Pattern Language Towns, Buildings, Construction (Cess Center for Environmental) (Christopher Alexander, Sara Ishikawa etc.) (Z-Library).pdf
    ```

  * The agent should then:

    * Identify which chapter begins around page 9.
    * Incrementally write transcribed markdown to an output file as it processes each page.
    * Stop when it reaches the end of that chapter or another natural stopping point.

* Using pdfwand to extract images

  * Extract pages with the `pdfwand convert` command:

    ```bash
    pdfwand convert "path/to/book.pdf" 9
    ```

  * The command outputs JSON with absolute image paths that can be read directly with the Read tool.
  * Use page ranges (`9-15`) or comma-separated lists (`9,10,11`) for multiple pages.
  * Extract pages incrementally as needed rather than all at once.
