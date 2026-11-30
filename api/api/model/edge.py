"""Edge of a graph."""

from __future__ import annotations

from api.model.attributes import AttributeValue, validate_attribute
from api.model.node import Node


class Edge:
    """A graph edge between two nodes. Holds Node references, not ids.

    Direction is defined by the graph (see Graph.is_directed), not by the edge.
    """

    def __init__(
        self,
        id: str,
        source: Node,
        target: Node,
        attributes: dict[str, AttributeValue] | None = None,
    ) -> None:
        self.id = id
        self.source = source
        self.target = target
        self.attributes: dict[str, AttributeValue] = {}
        for name, value in (attributes or {}).items():
            validate_attribute(name, value)
            self.attributes[name] = value

    def __repr__(self) -> str:
        return (
            f"Edge(id={self.id!r}, source={self.source.id!r}, "
            f"target={self.target.id!r}, attributes={self.attributes!r})"
        )
