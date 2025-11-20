"""CLI interface for llmpdf2md."""

import sys
from typing import Annotated

import typer

from llmpdf2md import __version__
from llmpdf2md.pdf_convert import convert_pages
from llmpdf2md.pdf_images import pdf_images
from llmpdf2md.pdf_info import pdf_info

app = typer.Typer(
    name="llmpdf2md",
    help="Convert PDFs to Markdown using LLMs",
    add_completion=False,
)


def version_callback(value: bool) -> None:
    """Print version and exit."""
    if value:
        typer.echo(f"llmpdf2md version {__version__}")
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
    """llmpdf2md - Convert PDFs to Markdown using LLMs."""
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


if __name__ == "__main__":
    app()
