"""Common utilities and mixins."""

from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from typing import Any


class JsonMixin:
    """Mixin to add JSON serialization to dataclasses."""

    def to_dict(self) -> dict[str, Any]:
        """
        Return a JSON-serializable dict representation.

        For dataclasses, this uses dataclasses.asdict, which also
        recursively converts nested dataclasses.
        """
        if is_dataclass(self):
            return asdict(self)
        # Fallback if you ever use this on a non-dataclass
        return self.__dict__

    def to_json(self, **json_kwargs: Any) -> str:
        """
        Return a JSON string representation.

        Extra keyword args are passed through to json.dumps
        (e.g. indent=2, sort_keys=True).
        """
        return json.dumps(self.to_dict(), **json_kwargs)
