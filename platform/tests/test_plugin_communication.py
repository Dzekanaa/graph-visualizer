from datetime import date

import pytest

from api.exceptions import InvalidParameterError
from api.model import Graph
from api.plugin import DataSourcePlugin, VisualizerPlugin
from core.plugins import PluginNotFoundError, PluginRegistry
from stub_data_source.plugin import StubDataSourcePlugin
from stub_visualizer.plugin import StubVisualizerPlugin

# TODO: once GraphService / WorkspaceManager exist in the platform, run these


@pytest.fixture
def data_source() -> StubDataSourcePlugin:
    return StubDataSourcePlugin()


@pytest.fixture
def visualizer() -> StubVisualizerPlugin:
    return StubVisualizerPlugin()


@pytest.fixture
def registry(data_source, visualizer) -> PluginRegistry:
    registry = PluginRegistry()
    registry.register_data_source(data_source)
    registry.register_visualizer(visualizer)
    return registry


def test_platform_sees_plugins_only_through_the_api(registry):
    (ds,) = registry.data_sources()
    (vis,) = registry.visualizers()

    assert isinstance(ds, DataSourcePlugin)
    assert isinstance(vis, VisualizerPlugin)
    assert (ds.identifier(), ds.name()) == ("stub-data-source", "Stub Data Source")
    assert (vis.identifier(), vis.name()) == ("stub-visualizer", "Stub Visualizer")


def test_platform_reads_the_parameters_a_data_source_needs(registry):
    parameters = registry.get_data_source("stub-data-source").parameters()

    assert [(p.name, p.value_type, p.required) for p in parameters] == [
        ("name_prefix", str, False)
    ]


def test_platform_loads_a_graph_from_a_data_source(registry, data_source):
    plugin = registry.get_data_source("stub-data-source")

    graph = plugin.load({})

    assert data_source.load_called
    assert isinstance(graph, Graph)
    assert len(graph.nodes()) == 3
    assert len(graph.edges()) == 3
    assert graph.get_node("n3").get_attribute("birthday") == date(1983, 11, 23)


def test_parameters_reach_the_data_source(registry, data_source):
    plugin = registry.get_data_source("stub-data-source")

    graph = plugin.load({"name_prefix": "#"})

    assert data_source.received_params == {"name_prefix": "#"}
    assert graph.get_node("n1").get_attribute("name") == "#Ana"


def test_invalid_parameters_are_reported_to_the_platform(registry):
    plugin = registry.get_data_source("stub-data-source")

    with pytest.raises(InvalidParameterError):
        plugin.load({"name_prefix": 42})
    with pytest.raises(InvalidParameterError):
        plugin.load({"unknown": "x"})


def test_platform_sends_a_graph_to_a_visualizer_and_gets_html(registry, visualizer):
    graph = registry.get_data_source("stub-data-source").load({})

    html = registry.get_visualizer("stub-visualizer").render(graph)

    assert html == StubVisualizerPlugin.HTML
    assert visualizer.received_graph is graph
    assert visualizer.render_count == 1


def test_platform_sends_a_subgraph_to_the_visualizer(registry, visualizer):
    graph = registry.get_data_source("stub-data-source").load({})
    subgraph = graph.subgraph([graph.get_node("n1"), graph.get_node("n2")])

    registry.get_visualizer("stub-visualizer").render(subgraph)

    assert visualizer.received_graph is subgraph
    assert [n.id for n in visualizer.received_graph.nodes()] == ["n1", "n2"]
    assert [e.id for e in visualizer.received_graph.edges()] == ["e1"]


def test_same_graph_can_be_shown_by_several_visualizers(registry):
    second = _SecondVisualizer()
    registry.register_visualizer(second)
    graph = registry.get_data_source("stub-data-source").load({})

    htmls = [v.render(graph) for v in registry.visualizers()]

    assert htmls == [StubVisualizerPlugin.HTML, "<p>second</p>"]
    assert second.received_graph is graph


def test_requesting_an_unknown_plugin_fails_clearly(registry):
    with pytest.raises(PluginNotFoundError):
        registry.get_data_source("json-data-source")
    with pytest.raises(PluginNotFoundError):
        registry.get_visualizer("block-visualizer")


class _SecondVisualizer(StubVisualizerPlugin):
    def identifier(self) -> str:
        return "second-visualizer"

    def render(self, graph: Graph) -> str:
        super().render(graph)
        return "<p>second</p>"
