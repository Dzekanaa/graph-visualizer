from datetime import date
from importlib.metadata import EntryPoint

import pytest

from api.exceptions import InvalidParameterError, PluginError
from api.model import Graph
from api.plugin import DataSourcePlugin, PluginParameter, VisualizerPlugin
from core.plugins import PluginLoader, PluginNotFoundError, PluginRegistry
from stub_data_source.plugin import StubDataSourcePlugin
from stub_visualizer.plugin import StubVisualizerPlugin

DATA_SOURCE_ID = "stub-data-source"
VISUALIZER_ID = "stub-visualizer"


def _stub_entry_points(group: str) -> list[EntryPoint]:
    announced = {
        PluginLoader.DATA_SOURCE_GROUP: EntryPoint(
            name=DATA_SOURCE_ID,
            value="stub_data_source.plugin:StubDataSourcePlugin",
            group=PluginLoader.DATA_SOURCE_GROUP,
        ),
        PluginLoader.VISUALIZER_GROUP: EntryPoint(
            name=VISUALIZER_ID,
            value="stub_visualizer.plugin:StubVisualizerPlugin",
            group=PluginLoader.VISUALIZER_GROUP,
        ),
    }
    return [announced[group]] if group in announced else []


@pytest.fixture
def registry() -> PluginRegistry:
    registry = PluginRegistry()
    registry.load_from(PluginLoader(_stub_entry_points))
    return registry


@pytest.fixture
def data_source(registry) -> StubDataSourcePlugin:
    return registry.get_data_source(DATA_SOURCE_ID)


@pytest.fixture
def visualizer(registry) -> StubVisualizerPlugin:
    return registry.get_visualizer(VISUALIZER_ID)


# TODO: once GraphService / WorkspaceManager and SearchQuery / FilterQuery exist

def _subgraph_where(graph: Graph, predicate) -> Graph:
    """Stand-in for the platform's search/filter: keep the nodes that match."""
    return graph.subgraph([n for n in graph.nodes() if predicate(n)])


#1. finds and loads the stub
def test_platform_finds_the_stub_data_source(registry):
    (found,) = registry.data_sources()

    assert isinstance(found, DataSourcePlugin)
    assert isinstance(found, StubDataSourcePlugin)
    assert found.identifier() == DATA_SOURCE_ID
    assert found.name() == "Stub Data Source"


def test_platform_finds_the_stub_visualizer(registry):
    (found,) = registry.visualizers()

    assert isinstance(found, VisualizerPlugin)
    assert isinstance(found, StubVisualizerPlugin)
    assert found.identifier() == VISUALIZER_ID
    assert found.name() == "Stub Visualizer"


def test_platform_reads_the_parameters_a_data_source_needs(data_source):
    parameters = data_source.parameters()

    assert [(p.name, p.value_type, p.required) for p in parameters] == [
        ("name_prefix", str, False)
    ]


#2. receives the Graph
def test_platform_loads_the_graph_from_the_stub(data_source):
    graph = data_source.load({})

    assert data_source.load_called
    assert isinstance(graph, Graph)
    assert graph.is_directed()
    assert [n.id for n in graph.nodes()] == ["n1", "n2", "n3"]
    assert [e.id for e in graph.edges()] == ["e1", "e2", "e3"]
    assert graph.has_cycle()


def test_graph_keeps_the_attribute_types(data_source):
    node = data_source.load({}).get_node("n1")

    assert isinstance(node.get_attribute("name"), str)
    assert isinstance(node.get_attribute("age"), int)
    assert isinstance(node.get_attribute("height"), float)
    assert isinstance(node.get_attribute("birthday"), date)


def test_parameters_reach_the_data_source(data_source):
    plain = [n.get_attribute("name") for n in data_source.load({}).nodes()]

    prefixed = data_source.load({"name_prefix": "#"})

    assert data_source.received_params == {"name_prefix": "#"}
    assert [n.get_attribute("name") for n in prefixed.nodes()] == ["#" + p for p in plain]


#3. graph -> visualizer -> HTML
def test_platform_sends_the_graph_to_the_visualizer_and_gets_html(data_source, visualizer):
    graph = data_source.load({})

    html = visualizer.render(graph)

    assert html == StubVisualizerPlugin.HTML
    assert visualizer.received_graph is graph  # the very same object
    assert visualizer.render_count == 1


def test_the_same_graph_can_be_shown_by_several_visualizers(registry, data_source):
    class SecondVisualizer(StubVisualizerPlugin):
        def identifier(self) -> str:
            return "second-visualizer"

        def render(self, graph: Graph) -> str:
            super().render(graph)
            return "<p>second</p>"

    second = SecondVisualizer()
    registry.register_visualizer(second)
    graph = data_source.load({})

    htmls = [v.render(graph) for v in registry.visualizers()]

    assert htmls == [StubVisualizerPlugin.HTML, "<p>second</p>"]
    assert second.received_graph is graph


#4. subgraph after search/filter
def test_visualizer_receives_the_subgraph_after_a_filter(data_source, visualizer):
    graph = data_source.load({})
    filtered = _subgraph_where(graph, lambda n: n.get_attribute("age") > 28)  # age > 28

    visualizer.render(filtered)

    assert visualizer.received_graph is filtered
    assert [n.id for n in visualizer.received_graph.nodes()] == ["n1", "n3"]
    assert [e.id for e in visualizer.received_graph.edges()] == ["e3"]  # n3 -> n1


def test_visualizer_receives_the_subgraph_after_a_search(data_source, visualizer):
    graph = data_source.load({})
    found = _subgraph_where(  # search "1.8": contains on the value of any attribute
        graph, lambda n: any("1.8" in str(v) for v in n.attributes.values())
    )

    visualizer.render(found)

    assert [n.id for n in visualizer.received_graph.nodes()] == ["n2"]
    assert visualizer.received_graph.edges() == []


def test_successive_queries_each_reach_the_visualizer(data_source, visualizer):
    graph = data_source.load({})
    g2 = _subgraph_where(graph, lambda n: n.get_attribute("age") > 28)  # filter
    g3 = _subgraph_where(g2, lambda n: n.get_attribute("age") > 35)  # filter again

    for current in (graph, g2, g3):
        visualizer.render(current)

    assert visualizer.render_count == 3
    assert visualizer.received_graph is g3
    assert [n.id for n in g3.nodes()] == ["n3"]
    assert len(graph.nodes()) == 3  # the original graph is not changed


#5. unknown plugin / bad parameters
def test_unknown_plugin_name_is_reported(registry):
    with pytest.raises(PluginNotFoundError) as error:
        registry.get_data_source("json-data-source")
    assert "json-data-source" in str(error.value)
    assert DATA_SOURCE_ID in str(error.value)  # tells what is available

    with pytest.raises(PluginNotFoundError):
        registry.get_visualizer("block-visualizer")


def test_unknown_plugin_is_a_plugin_error(registry):
    with pytest.raises(PluginError):
        registry.get_visualizer("block-visualizer")


def test_missing_required_parameter_is_reported(registry):
    class NeedsPath(StubDataSourcePlugin):
        def identifier(self) -> str:
            return "needs-path"

        def parameters(self) -> list[PluginParameter]:
            return [PluginParameter("path", "Path to the file", str, required=True)]

    registry.register_data_source(NeedsPath())
    plugin = registry.get_data_source("needs-path")

    with pytest.raises(InvalidParameterError, match="path"):
        plugin.load({})
    assert plugin.load_count == 1  # the call reached the plugin


def test_unknown_parameter_is_reported(data_source):
    with pytest.raises(InvalidParameterError, match="unknown"):
        data_source.load({"unknown": "x"})


def test_parameter_of_the_wrong_type_is_reported(data_source):
    with pytest.raises(InvalidParameterError, match="name_prefix"):
        data_source.load({"name_prefix": 42})


def test_a_failed_load_does_not_break_the_next_one(data_source):
    with pytest.raises(InvalidParameterError):
        data_source.load({"unknown": "x"})

    graph = data_source.load({})

    assert len(graph.nodes()) == 3
