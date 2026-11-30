from __future__ import annotations

from typing import TYPE_CHECKING, Any

from core.graph_query import GraphQuery

if TYPE_CHECKING:
    from api.model import Graph


class Workspace:
    # Workspace = data source + active search/filter queries.
    #
    # Queries are applied successively: G1 (source graph) -> G2 -> G3 ...
    # Every query is applied on the result of the previous one.
    #  - the source graph is never changed (queries return NEW graphs)
    #  - every intermediate graph is kept, so undo() is a step back and reset() goes back to G1
    #  - a query that fails (e.g. FilterTypeError) leaves the workspace as it was

    def __init__(
        self,
        id: str,
        data_source_id: str,
        parameters: dict[str, Any],
        source_graph: Graph,
    ) -> None:
        self.id = id
        self.data_source_id = data_source_id
        self.parameters = dict(parameters)
        self._source_graph = source_graph
        self._queries: list[GraphQuery] = []
        self._graphs: list[Graph] = [source_graph]  # [G1, G2, G3, ...]; the last one is the current graph

    @property
    def source_graph(self) -> Graph:
        # The original graph (G1) loaded from the data source
        return self._source_graph

    @property
    def queries(self) -> tuple[GraphQuery, ...]:
        # Active search/filter queries, in the order they were applied
        return tuple(self._queries)

    def current_graph(self) -> Graph:
        # Result of all active queries (the source graph if there are none)
        return self._graphs[-1]

    def apply(self, query: GraphQuery) -> Graph:
        # Applies the query on the current graph and returns the new current graph
        # If the query raises, nothing is changed
        result = query.apply(self.current_graph())
        self._queries.append(query)
        self._graphs.append(result)
        return result

    def undo(self) -> Graph:
        # Removes the last query and returns the current graph (does nothing if there are no queries)
        if self._queries:
            self._queries.pop()
            self._graphs.pop()
        return self.current_graph()

    def reset(self) -> Graph:
        # Removes all queries and returns the original graph
        self._queries.clear()
        del self._graphs[1:]
        return self.current_graph()