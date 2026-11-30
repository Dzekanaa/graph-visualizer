import pytest

from api.model import Edge, Graph, Node
from api.plugin import VisualizerPlugin
from stub_visualizer.plugin import StubVisualizerPlugin


@pytest.fixture
def plugin() -> StubVisualizerPlugin:
    return StubVisualizerPlugin()


@pytest.fixture
def graph() -> Graph:
    g = Graph(directed=False)
    a, b = Node("a", {"x": 1}), Node("b", {"x": 2})
    g.add_node(a)
    g.add_node(b)
    g.add_edge(Edge("ab", a, b))
    return g


def test_is_a_visualizer_plugin(plugin):
    assert isinstance(plugin, VisualizerPlugin)
    assert plugin.identifier() == "stub-visualizer"
    assert plugin.name() == "Stub Visualizer"


def test_render_returns_known_html(plugin, graph):
    html = plugin.render(graph)

    assert html == StubVisualizerPlugin.HTML
    assert html == '<div class="stub-visualizer">stub visualizer output</div>'


def test_render_returns_same_html_for_any_graph(plugin, graph):
    assert plugin.render(graph) == plugin.render(Graph())


def test_nothing_received_before_render(plugin):
    assert plugin.received_graph is None
    assert plugin.render_count == 0


def test_stores_the_graph_it_received(plugin, graph):
    plugin.render(graph)

    assert plugin.received_graph is graph  # not copy
    assert plugin.render_count == 1


def test_keeps_only_the_last_graph(plugin, graph):
    other = Graph()

    plugin.render(graph)
    plugin.render(other)

    assert plugin.received_graph is other
    assert plugin.render_count == 2
