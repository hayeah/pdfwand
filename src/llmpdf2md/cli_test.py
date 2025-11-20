"""Tests for CLI interface."""

from typer.testing import CliRunner

from llmpdf2md.cli import app

runner = CliRunner()


def test_version() -> None:
    """Test version command."""
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "llmpdf2md version" in result.stdout


def test_convert_command() -> None:
    """Test convert command."""
    result = runner.invoke(app, ["convert", "test.pdf"])
    assert result.exit_code == 0
    assert "Converting test.pdf" in result.stdout
