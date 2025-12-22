Scanned PDF to markdown agent

* Example user prompt and strict workflow

  * Example prompt:

    ```text
    start from page 9, transcribe the chapter

    /Users/me/Downloads/example.pdf
    ```

  * DO NOT guess how many PDF pages you need to view. View page, transcribe, view next page, transcribe next page, etc.

  * Pseudo-code for the agent (follow strictly):

    1. Parse the user’s starting page `P_start` and any natural-language stopping hint.
    2. Decide an initial output filename using the naming rule below.
    3. As soon as you know the starting page and filename, run a single command of the form:

       ```bash
       cat << 'EOF' > "<output-file>"
       # (start file with a short heading or context, if appropriate)
       EOF
       ```

       This should happen **before** any OCR so that the file exists quickly.
    4. For `page = P_start, P_start + 1, ...` do:

       a. Use `pdfwand convert` (or equivalent) to extract **only that page**.  
       b. Run OCR on the page image.  
       c. Convert that single page to markdown, respecting all rules in this document.  
       d. **Append** the page’s markdown directly to the output file using:

          ```bash
          cat << 'EOF' >> "<output-file>"
          ...page markdown here...
          EOF
          ```

          - Do **not** rebuild the whole file each time.  
          - Do **not** hold back multiple pages—write each page as soon as it is ready.
          - Do **not** guess how many pages you need. Actually read the page to decide.
       e. After writing the page, immediately check headings and layout to decide whether the chapter/section has ended.
          - If end-of-section is detected, **stop**; do not read or request more pages.
          - Otherwise, continue with the next page in the sequence.
    5. During this loop:
       * **DO NOT ECHO** the full page transcription or full file contents into chat unless the user explicitly asks.  
       * It is acceptable to send very short status updates (e.g. “wrote page 18 to file”), but keep content minimal.

* Output file naming

  * Name the output file using:

    ```text
    <page-start>__<section-subtitle>.md
    ```

    * `page-start` is the page number where you start transcribing.
    * `section-subtitle` is a short, kebab-case summary of the chapter or section starting on `P_start` (e.g. `summary-of-the-language`).  
    * Put the file in an appropriate sandbox or output directory as directed by the user.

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

* Using pdfwand to extract images

  * Extract pages with the `pdfwand convert` command:

    ```bash
    pdfwand convert "path/to/book.pdf" 9
    ```

  * The command outputs JSON with absolute image paths that can be read directly with the Read tool.
  * Use page ranges (`9-15`) or comma-separated lists (`9,10,11`) for multiple pages.
  * Extract pages incrementally as needed rather than all at once.
