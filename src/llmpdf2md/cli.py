"""CLI interface for llmpdf2md."""

from typing import Annotated

import typer

from llmpdf2md import __version__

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
def convert(
    pdf_path: Annotated[str, typer.Argument(help="Path to the PDF file")],
    output: Annotated[
        str | None,
        typer.Option("--output", "-o", help="Output markdown file path"),
    ] = None,
) -> None:
    """Convert a PDF file to Markdown."""
    typer.echo(f"Converting {pdf_path}...")
    if output:
        typer.echo(f"Output will be saved to {output}")
    # TODO: Implement PDF to Markdown conversion
    typer.echo("Conversion complete!")


if __name__ == "__main__":
    app()
