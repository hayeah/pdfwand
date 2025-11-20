"""Tests for common utilities and mixins."""

import json
from dataclasses import dataclass

from llmpdf2md.common import JsonMixin


@dataclass
class SampleData(JsonMixin):
    """Sample dataclass for testing."""

    name: str
    count: int
    active: bool = True


@dataclass
class NestedData(JsonMixin):
    """Nested dataclass for testing."""

    title: str
    sample: SampleData


class TestJsonMixin:
    """Tests for JsonMixin."""

    def test_to_dict(self):
        """Test to_dict returns a dictionary."""
        data = SampleData(name="test", count=42)
        result = data.to_dict()

        assert isinstance(result, dict)
        assert result["name"] == "test"
        assert result["count"] == 42
        assert result["active"] is True

    def test_to_json(self):
        """Test to_json returns a JSON string."""
        data = SampleData(name="test", count=42)
        result = data.to_json()

        assert isinstance(result, str)
        parsed = json.loads(result)
        assert parsed["name"] == "test"
        assert parsed["count"] == 42

    def test_to_json_with_indent(self):
        """Test to_json accepts json.dumps kwargs."""
        data = SampleData(name="test", count=42)
        result = data.to_json(indent=2)

        assert isinstance(result, str)
        assert "\n" in result  # Indented JSON has newlines
        parsed = json.loads(result)
        assert parsed["name"] == "test"

    def test_nested_dataclass(self):
        """Test serialization of nested dataclasses."""
        inner = SampleData(name="inner", count=10)
        outer = NestedData(title="outer", sample=inner)

        result = outer.to_dict()

        assert result["title"] == "outer"
        assert isinstance(result["sample"], dict)
        assert result["sample"]["name"] == "inner"
        assert result["sample"]["count"] == 10

    def test_to_json_nested(self):
        """Test JSON serialization of nested dataclasses."""
        inner = SampleData(name="inner", count=10)
        outer = NestedData(title="outer", sample=inner)

        result = outer.to_json()
        parsed = json.loads(result)

        assert parsed["title"] == "outer"
        assert parsed["sample"]["name"] == "inner"
