# Stub objects for testing the communication between the platform and the plugins.
# They record what the platform sent to them and return known values.
from __future__ import annotations

from datetime import date
from typing import Any

from api.model import Edge, Graph, Node
from api.plugin import DataSourcePlugin, PluginParameter, VisualizerPlugin


def make_graph() -> Graph:
    g = Graph(directed=True)
    ana = Node("n1", {"name": "Ana", "age": 30, "joined": date(2020, 5, 1)})
    pera = Node("n2", {"name": "Pera", "age": 25, "joined": date(2022, 1, 15)})
    jova = Node("n3", {"name": "Jova", "age": 41, "joined": date(2019, 9, 9)})
    for node in (ana, pera, jova):
        g.add_node(node)
    g.add_edge(Edge("e1", ana, pera))
    g.add_edge(Edge("e2", pera, jova))
    g.add_edge(Edge("e3", jova, ana))
    return g


class StubDataSourcePlugin(DataSourcePlugin):
    def __init__(self, graph: Graph | None = None) -> None:
        self.graph_to_return = graph if graph is not None else make_graph()
        self.load_called = False
        self.load_count = 0
        self.received_params: dict[str, Any] | None = None

    def identifier(self) -> str:
        return "stub-data-source"

    def name(self) -> str:
        return "Stub Data Source"

    def parameters(self) -> list[PluginParameter]:
        return [PluginParameter("path", "Path to the data", str, required=False, default="")]

    def load(self, params: dict[str, Any]) -> Graph:
        self.load_called = True
        self.load_count += 1
        self.received_params = params
        return self.graph_to_return


class StubVisualizerPlugin(VisualizerPlugin):
    def __init__(self, html: str = "<div>stub</div>") -> None:
        self.html_to_return = html
        self.received_graph: Graph | None = None
        self.render_count = 0

    def identifier(self) -> str:
        return "stub-visualizer"

    def name(self) -> str:
        return "Stub Visualizer"

    def render(self, graph: Graph) -> str:
        self.received_graph = graph
        self.render_count += 1
        return self.html_to_return


class StubRegistry:
    # TODO(plugin-registry): replace with the real PluginRegistry when it is implemented.
    #   Same methods that GraphService uses: get_data_source, get_visualizer, data_sources, visualizers.
    def __init__(self, data_sources=(), visualizers=()) -> None:
        self._data_sources = {p.identifier(): p for p in data_sources}
        self._visualizers = {p.identifier(): p for p in visualizers}

    def get_data_source(self, identifier: str) -> DataSourcePlugin:
        return self._data_sources[identifier]

    def get_visualizer(self, identifier: str) -> VisualizerPlugin:
        return self._visualizers[identifier]

    def data_sources(self) -> list[DataSourcePlugin]:
        return list(self._data_sources.values())

    def visualizers(self) -> list[VisualizerPlugin]:
        return list(self._visualizers.values())