from __future__ import annotations

from typing import TYPE_CHECKING

from core.exceptions import InvalidQueryError
from core.graph_query import GraphQuery

if TYPE_CHECKING:
    from api.model import Graph, Node


class SearchQuery(GraphQuery):
    # Search by text: *contains* upon attribute names and values.

    # Case insensitive
    # Trimming ("  Exm" => "exm")
    # Values of different types compared with str(value); date searched through ISO format ('2024-03-15')
    # Node id is NOT searched (unless it's also an attribute)
    # Empty (white characters) query throws 'InvalidQueryError'
    # Query with no results found returns an empty graph

    def __init__(self, text: str) -> None:
        if not isinstance(text, str) or not text.strip():
            raise InvalidQueryError("Search query must not be empty.")
        self.text = text
        self._needle = text.strip().casefold()

    def apply(self, graph: Graph) -> Graph:
        # Returns a new sub graph (matched nodes + edges between them)
        matching = [node for node in graph.nodes() if self.matches(node)]
        return graph.subgraph(matching)

    def matches(self, node: Node) -> bool:
        # True if query is contained in at least one attribute name or value of the node
        for name, value in node.attributes.items():
            if self._needle in name.casefold():
                return True
            if self._needle in str(value).casefold():
                return True
        return False