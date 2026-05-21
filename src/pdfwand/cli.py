"""CLI interface for pdfwand."""

import json
import sys
from typing import Annotated

import typer

from pdfwand import __version__
from pdfwand.pdf_convert import convert_pages
from pdfwand.pdf_images import pdf_images
from pdfwand.pdf_info import pdf_info
from pdfwand.pdf_metadata import pdf_metadata, write_metadata as write_pdf_metadata
from pdfwand.pdf_outline import read_outline, write_outline_from_json

app = typer.Typer(
    name="pdfwand",
    help="Convert PDFs to Markdown using LLMs",
    add_completion=False,
)

# Subcommand group for write operations
write_app = typer.Typer(help="Write/modify PDF properties")
app.add_typer(write_app, name="write")


def version_callback(value: bool) -> None:
    """Print version and exit."""
    if value:
        typer.echo(f"pdfwand version {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            "-v",
            help="Show version and exit",
            callback=version_callback,
            is_eager=True,
        ),
    ] = False,
) -> None:
    """pdfwand - Convert PDFs to Markdown using LLMs."""
    pass


@app.command()
def info(
    pdf_path: Annotated[str, typer.Argument(help="Path to the PDF file")],
    format: Annotated[
        str,
        typer.Option("--format", help="Output format (json or text)"),
    ] = "json",
) -> None:
    """Get PDF metadata and determine if it's a scanned PDF."""
    try:
        info_result = pdf_info(pdf_path)

        if format == "json":
            output = info_result.to_json(indent=2)
            typer.echo(output)
        else:
            typer.echo(info_result.to_text())

        # Warn if not scanned
        if not info_result.is_scanned and info_result.text_coverage_percent > 50:
            typer.echo(
                f"\nWarning: This PDF appears to have a text layer "
                f"({info_result.text_coverage_percent:.0f}% text coverage).",
                err=True,
            )
            typer.echo(
                "This tool is designed for scanned PDFs. "
                "Consider using a different approach.",
                err=True,
            )

    except Exception as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)


@app.command()
def images(
    pdf_path: Annotated[str, typer.Argument(help="Path to the PDF file")],
) -> None:
    """List all images in a PDF with metadata (similar to pdfimages -list)."""
    images_info = pdf_images(pdf_path)
    output = images_info.to_json(indent=2)
    typer.echo(output)


@app.command()
def metadata(
    pdf_path: Annotated[str, typer.Argument(help="Path to the PDF file")],
) -> None:
    """Get PDF document metadata (title, author, dates, etc.)."""
    try:
        result = pdf_metadata(pdf_path)
        output = result.to_json(indent=2)
        typer.echo(output)
    except Exception as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)


@app.command()
def toc(
    pdf_path: Annotated[str, typer.Argument(help="Path to the PDF file")],
) -> None:
    """Get PDF table of contents (bookmarks/outline) as JSON."""
    try:
        result = read_outline(pdf_path)
        output = result.to_json(indent=2)
        typer.echo(output)
    except Exception as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)


@app.command("cat")
def cat_files(
    files: Annotated[
        list[str],
        typer.Argument(help="Text files to concatenate to stdout without added separators"),
    ],
) -> None:
    """Concatenate text files to stdout without adding newlines."""
    try:
        for file_path in files:
            with open(file_path, encoding="utf-8") as f:
                sys.stdout.write(f.read())
    except FileNotFoundError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)
    except OSError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)


@app.command()
def convert(
    pdf_path: Annotated[str, typer.Argument(help="Path to the PDF file")],
    page_spec: Annotated[
        str,
        typer.Argument(help='Page specification (e.g., "1", "1,3,5", "1-5", "all")'),
    ],
    output_dir: Annotated[
        str | None,
        typer.Option("--output-dir", help="Directory for output images"),
    ] = None,
    format: Annotated[
        str,
        typer.Option("--format", help="Image format (png or jpeg)"),
    ] = "png",
    dpi: Annotated[
        int,
        typer.Option("--dpi", help="Resolution in DPI"),
    ] = 150,
    prefix: Annotated[
        str,
        typer.Option("--prefix", help="Filename prefix"),
    ] = "page",
) -> None:
    """Extract one or more pages as images."""
    try:
        result = convert_pages(
            pdf_path=pdf_path,
            page_spec=page_spec,
            output_dir=output_dir,
            format=format,
            dpi=dpi,
            prefix=prefix,
        )

        # Output JSON result
        output = result.to_json(indent=2)
        typer.echo(output)

        # Check for errors
        errors = [p for p in result.pages if p.error]
        if errors:
            typer.echo(
                f"\nWarning: {len(errors)} page(s) failed to convert.",
                err=True,
            )
            sys.exit(1)

    except ValueError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)
    except Exception as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)


@write_app.command("toc")
def write_toc(
    pdf_path: Annotated[str, typer.Argument(help="Path to the PDF file")],
    toc_json: Annotated[str, typer.Argument(help="Path to TOC JSON specification file")],
    output: Annotated[
        str | None,
        typer.Option("--output", "-o", help="Output PDF path (default: replaces input file)"),
    ] = None,
    backup: Annotated[
        bool,
        typer.Option("--backup/--no-backup", help="Create backup at <input>.backup.pdf (only when -o not specified)"),
    ] = True,
) -> None:
    """Add table of contents (bookmarks/outline) to a PDF from JSON specification."""
    try:
        result = write_outline_from_json(pdf_path, toc_json, output, backup)
        output_json = result.to_json(indent=2)
        typer.echo(output_json)

    except FileNotFoundError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)
    except ValueError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)
    except Exception as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)


@write_app.command("metadata")
def write_metadata(
    pdf_path: Annotated[str, typer.Argument(help="Path to the PDF file")],
    metadata_json: Annotated[str, typer.Argument(help="Path to metadata JSON file")],
    backup: Annotated[
        bool,
        typer.Option("--backup/--no-backup", help="Create backup before modifying"),
    ] = False,
) -> None:
    """Write metadata to a PDF file from a JSON specification."""
    try:
        result = write_pdf_metadata(pdf_path, metadata_json, backup)
        output = result.to_json(indent=2)
        typer.echo(output)
    except FileNotFoundError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)
    except json.JSONDecodeError as e:
        typer.echo(f"Error: Invalid JSON - {e}", err=True)
        raise typer.Exit(code=1)
    except Exception as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
