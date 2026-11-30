"""Attribute value type shared by nodes and edges."""

from datetime import date

# Values keep their real type (they are NOT all stored as str).
AttributeValue = int | str | float | date

_ALLOWED_TYPES = (int, str, float, date)


def validate_attribute(name: str, value: object) -> None:
    """Raise TypeError if `value` is not a supported attribute type."""
    if not isinstance(name, str):
        raise TypeError(f"Attribute name must be str, got {type(name).__name__}")
    if isinstance(value, bool) or not isinstance(value, _ALLOWED_TYPES):
        raise TypeError(
            f"Attribute '{name}' has unsupported type {type(value).__name__}; "
            "allowed types: int, str, float, date"
        )
