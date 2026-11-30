"""Node of a graph."""

from __future__ import annotations

from api.model.attributes import AttributeValue, validate_attribute


class Node:
    """A graph node with an id and typed attributes."""

    def __init__(
        self, id: str, attributes: dict[str, AttributeValue] | None = None
    ) -> None:
        self.id = id
        self.attributes: dict[str, AttributeValue] = {}
        for name, value in (attributes or {}).items():
            self.set_attribute(name, value)

    def get_attribute(self, name: str) -> AttributeValue:
        """Return the attribute value. Raises KeyError if it does not exist."""
        try:
            return self.attributes[name]
        except KeyError:
            raise KeyError(f"Node '{self.id}' has no attribute '{name}'") from None

    def set_attribute(self, name: str, value: AttributeValue) -> None:
        """Set an attribute. Raises TypeError for unsupported value types."""
        validate_attribute(name, value)
        self.attributes[name] = value

    def has_attribute(self, name: str) -> bool:
        return name in self.attributes

    def __repr__(self) -> str:
        return f"Node(id={self.id!r}, attributes={self.attributes!r})"
