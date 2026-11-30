"""Conversion of raw strings into typed attribute values."""

from __future__ import annotations

import re
from datetime import date

from api.model.attributes import AttributeValue

_INT_RE = re.compile(r"[+-]?\d+")
_FLOAT_RE = re.compile(r"[+-]?(\d+\.\d*|\.\d+|\d+)([eE][+-]?\d+)?")


class ValueConverter:
    """Utility for converting raw strings (JSON, CSV, filter input) to
    `int`, `float`, `date` or `str`."""

    @staticmethod
    def convert(raw: str) -> AttributeValue:
        """Guess the type of `raw`.

        Tries int, then float, then ISO date (YYYY-MM-DD); anything else stays
        a str. Strings like "nan" or "inf" stay str.
        """
        text = raw.strip()
        if _INT_RE.fullmatch(text):
            return int(text)
        if _FLOAT_RE.fullmatch(text):
            return float(text)
        try:
            return date.fromisoformat(text)
        except ValueError:
            return raw

    @staticmethod
    def convert_to(raw: str, target: type) -> AttributeValue:
        """Convert `raw` to the given type.

        Args:
            raw: The raw string.
            target: One of `int`, `float`, `str`, `date`.

        Raises:
            ValueError: If `raw` cannot be converted to `target`.
            TypeError: If `target` is not a supported type.
        """
        if target is str:
            return raw
        text = raw.strip()
        if target is int:
            if _INT_RE.fullmatch(text):
                return int(text)
        elif target is float:
            if _INT_RE.fullmatch(text) or _FLOAT_RE.fullmatch(text):
                return float(text)
        elif target is date:
            try:
                return date.fromisoformat(text)
            except ValueError:
                pass
        else:
            raise TypeError(f"Unsupported target type: {target!r}")
        raise ValueError(f"Cannot convert {raw!r} to {target.__name__}")
