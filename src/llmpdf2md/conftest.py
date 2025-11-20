"""Pytest configuration and fixtures."""

import pytest


@pytest.fixture
def sample_pdf_path() -> str:
    """Return a sample PDF file path."""
    return "fixtures/sample.pdf"
