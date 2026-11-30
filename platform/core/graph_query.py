"""Apstrakcija upita nad grafom (Strategy pattern).

`Workspace` cuva listu `GraphQuery` objekata i primenjuje ih sukcesivno
(G1 -> G2 -> G3 ...). Konkretne strategije su `SearchQuery` i `FilterQuery`.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

# TODO(api): api.model.Graph required.
# from typing import TYPE_CHECKING
#
# if TYPE_CHECKING:
#     from api.model import Graph


class GraphQuery(ABC):
    pass
    # Strategy of which a new graph is formed from the existing one

    #@abstractmethod
    #def apply(self, graph: Graph) -> Graph:
    #    """Primenjuje upit i vraca NOVI graf; ulazni graf se ne menja."""
