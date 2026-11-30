from __future__ import annotations

from api.model import Graph
from api.plugin import VisualizerPlugin


class StubVisualizerPlugin(VisualizerPlugin):

    IDENTIFIER = "stub-visualizer"
    NAME = "Stub Visualizer"
    HTML = '<div class="stub-visualizer">stub visualizer output</div>'

    def __init__(self) -> None:
        self.received_graph: Graph | None = None
        self.render_count: int = 0

    #Plugin API
    def identifier(self) -> str:
        return self.IDENTIFIER

    def name(self) -> str:
        return self.NAME

    #VisualizerPlugin API
    def render(self, graph: Graph) -> str:
        self.received_graph = graph
        self.render_count += 1
        return self.HTML
