from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from api.model import Graph


class GraphQuery(ABC):
    # Strategy of which a new graph is formed from the existing one

    @abstractmethod
    def apply(self, graph: Graph) -> Graph:
        # Applies the query and returns a NEW graph; the input graph stays unchanged
        pass