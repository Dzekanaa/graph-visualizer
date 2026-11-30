from __future__ import annotations

from datetime import date
from typing import Any

from api.model import Edge, Graph, Node
from api.plugin import DataSourcePlugin, PluginParameter


class StubDataSourcePlugin(DataSourcePlugin):
    IDENTIFIER = "stub-data-source"
    NAME = "Stub Data Source"
    NAME_PREFIX = "name_prefix"

    def __init__(self) -> None:
        self.load_calls: list[dict[str, Any]] = []

    #Plugin API
    def identifier(self) -> str:
        return self.IDENTIFIER

    def name(self) -> str:
        return self.NAME

    #DataSourcePlugin API
    def parameters(self) -> list[PluginParameter]:
        return [
            PluginParameter(
                name=self.NAME_PREFIX,
                description="Text prepended to the name of every node",
                value_type=str,
                required=False,
                default="",
            )
        ]

    def load(self, params: dict[str, Any]) -> Graph:
        self.load_calls.append(dict(params))
        self.validate_params(params)

        prefix = params.get(self.NAME_PREFIX)
        if prefix is None:
            prefix = ""

        graph = Graph(directed=True)
        n1 = Node("n1", {"name": prefix + "Ana", "age": 30,
                         "height": 1.65, "birthday": date(1994, 3, 12)})
        n2 = Node("n2", {"name": prefix + "Pera", "age": 25,
                         "height": 1.80, "birthday": date(1999, 7, 1)})
        n3 = Node("n3", {"name": prefix + "Jova", "age": 41,
                         "height": 1.72, "birthday": date(1983, 11, 23)})
        for node in (n1, n2, n3):
            graph.add_node(node)

        graph.add_edge(Edge("e1", n1, n2, {"relation": "friend", "weight": 0.5,
                                           "since": date(2015, 9, 1)}))
        graph.add_edge(Edge("e2", n2, n3, {"relation": "colleague", "weight": 1.0,
                                           "since": date(2020, 1, 15)}))
        graph.add_edge(Edge("e3", n3, n1, {"relation": "sibling", "weight": 2.5,
                                           "since": date(1994, 3, 12)}))
        return graph

    #test helpers
    @property
    def load_called(self) -> bool:
        return bool(self.load_calls)

    @property
    def load_count(self) -> int:
        return len(self.load_calls)

    @property
    def received_params(self) -> dict[str, Any] | None:
        return self.load_calls[-1] if self.load_calls else None