"""Pretraga grafa (issue: feature-search).

Upit je proizvoljan tekst. Cvor zadovoljava upit ako upit sadrzi (operacija
*contains*) u nazivu nekog atributa ILI u vrednosti nekog atributa. Poredjenje
je case-insensitive. Rezultat je NOV podgraf (cvorovi + grane izmedju njih),
a ne samo isticanje cvorova.
"""
from __future__ import annotations

from core.exceptions import InvalidQueryError
from core.graph_query import GraphQuery

# TODO(api): (api.model.Graph, Node) required.
# from typing import TYPE_CHECKING
#
# if TYPE_CHECKING:
#     from api.model import Graph, Node


class SearchQuery(GraphQuery):
    # Search by text: *contains* upon attribute names and values.

    # Case insensitive
    # Trimming ("  Exm" => "exm")
    # Values of different types compared with str(value); date searched through ISO format ('2024-03-15')
    # Node id will affected by the search (unless it's also an attribute)
    # Empty (white characters) query throws 'InvalidQueryError'
    # Query with no results found returns an empty graph

    def __init__(self, text: str) -> None:
        if not isinstance(text, str) or not text.strip():
            raise InvalidQueryError("Search query must not be empty.")
        self.text = text
        self._needle = text.strip().casefold()

    # def apply(self, graph: Graph) -> Graph:
    #     """Vraca novi podgraf koji cine pronadjeni cvorovi i grane medju njima."""
    #     matching = [node for node in graph.nodes() if self.matches(node)]
    #     return graph.subgraph(matching)

    # def matches(self, node: Node) -> bool:
    #     """True ako upit sadrzi naziv ili vrednost bar jednog atributa cvora."""
    #     for name, value in node.attributes.items():
    #         if self._needle in name.casefold():
    #             return True
    #         if self._needle in str(value).casefold():
    #             return True
    #     return False
