.PHONY: help install install-dev test test-cov format lint type-check clean all

help:
	@echo "Available commands:"
	@echo "  make install      - Install the package"
	@echo "  make install-dev  - Install the package with dev dependencies"
	@echo "  make install-tool - Install as a CLI tool with uv"
	@echo "  make test         - Run tests"
	@echo "  make test-cov     - Run tests with coverage"
	@echo "  make format       - Format code with ruff"
	@echo "  make lint         - Lint code with ruff"
	@echo "  make type-check   - Run type checking with pyright"
	@echo "  make clean        - Clean build artifacts"
	@echo "  make all          - Run format, lint, type-check, and test"

install:
	uv pip install -e .

install-dev:
	uv pip install -e ".[dev]"

install-tool:
	uv tool install -e .

test:
	uv run pytest

test-cov:
	uv run pytest --cov=src --cov-report=term-missing --cov-report=html

format:
	uv run ruff format src
	uv run ruff check --fix src

lint:
	uv run ruff check src

type-check:
	uv run pyright

clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info
	rm -rf .pytest_cache
	rm -rf .ruff_cache
	rm -rf htmlcov/
	rm -rf .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

all: format lint type-check test
