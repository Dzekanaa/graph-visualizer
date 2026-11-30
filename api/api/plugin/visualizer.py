"""Visualizer plugin abstraction."""

from __future__ import annotations

from abc import abstractmethod

from api.model.graph import Graph
from api.plugin.plugin import Plugin


class VisualizerPlugin(Plugin):
    """A plugin that turns a `Graph` into HTML."""

    @abstractmethod
    def render(self, graph: Graph) -> str:
        """Render the graph.

        Args:
            graph: The graph (or subgraph) to display.

        Returns:
            An HTML (or SVG) string. Mark every node element with a
            `data-node-id` attribute so the platform can sync selection
            between views.
        """
