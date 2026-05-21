"""Tests for CLI interface."""

import os
from pathlib import Path
import tempfile

import fitz  # PyMuPDF
from typer.testing import CliRunner

from pdfwand.cli import app

runner = CliRunner()


def test_version() -> None:
    """Test version command."""
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "pdfwand version" in result.stdout


def test_info_command() -> None:
    """Test info command with scanned PDF."""
    # Create a temporary PDF
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        doc = fitz.open()
        page = doc.new_page(width=612, height=792)
        doc.save(f.name)
        doc.close()

        try:
            result = runner.invoke(app, ["info", f.name])
            assert result.exit_code == 0
            assert "total_pages" in result.stdout
            assert "is_scanned" in result.stdout
        finally:
            os.unlink(f.name)


def test_convert_command() -> None:
    """Test convert command."""
    # Create a temporary PDF
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        doc = fitz.open()
        page = doc.new_page(width=612, height=792)
        doc.save(f.name)
        doc.close()

        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                result = runner.invoke(app, ["convert", f.name, "1", "--output-dir", tmpdir])
                assert result.exit_code == 0
                assert "pdf_path" in result.stdout
                assert "pages" in result.stdout
        finally:
            os.unlink(f.name)


def test_cat_command_concatenates_without_added_newlines(tmp_path: Path) -> None:
    """Test cat command writes file contents exactly in order."""
    first = tmp_path / "first.md"
    second = tmp_path / "second.md"
    first.write_text("Paragraph starts", encoding="utf-8")
    second.write_text(" and continues.\n\nNext paragraph.\n", encoding="utf-8")

    result = runner.invoke(app, ["cat", str(first), str(second)])

    assert result.exit_code == 0
    assert result.stdout == "Paragraph starts and continues.\n\nNext paragraph.\n"


def test_cat_command_reports_missing_file(tmp_path: Path) -> None:
    """Test cat command exits non-zero for a missing file."""
    missing = tmp_path / "missing.md"

    result = runner.invoke(app, ["cat", str(missing)])

    assert result.exit_code == 1
    assert "Error:" in result.stderr
