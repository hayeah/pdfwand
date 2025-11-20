"""Tests for CLI interface."""

import os
import tempfile

import fitz  # PyMuPDF
from typer.testing import CliRunner

from llmpdf2md.cli import app

runner = CliRunner()


def test_version() -> None:
    """Test version command."""
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "llmpdf2md version" in result.stdout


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
