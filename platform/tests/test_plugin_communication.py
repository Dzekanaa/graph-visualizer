from datetime import date
from importlib.metadata import EntryPoint

import pytest

from api.exceptions import InvalidParameterError, PluginError
from api.model import Graph
from api.plugin import DataSourcePlugin, PluginParameter, VisualizerPlugin
from core.exceptions import FilterTypeError, InvalidQueryError
from core.graph_service import GraphService
from core.plugins import PluginLoader, PluginNotFoundError, PluginRegistry
from tests.stubs import StubDataSourcePlugin
from tests.stubs import StubVisualizerPlugin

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


@pytest.fixture
def service(registry) -> GraphService:
    return GraphService(registry)


@pytest.fixture
def workspace(service):
    return service.create_workspace(DATA_SOURCE_ID, {})


def ids(graph: Graph) -> list[str]:
    return [n.id for n in graph.nodes()]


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


#4. subgraph after search/filter (real GraphService, SearchQuery, FilterQuery)
def test_visualizer_receives_the_subgraph_after_a_filter(service, workspace, visualizer):
    service.filter(workspace.id, "age > 28")

    service.visualize(workspace.id, VISUALIZER_ID)

    assert visualizer.received_graph is workspace.current_graph()
    assert ids(visualizer.received_graph) == ["n1", "n3"]
    assert [e.id for e in visualizer.received_graph.edges()] == ["e3"]  # n3 -> n1


def test_visualizer_receives_the_subgraph_after_a_search(service, workspace, visualizer):
    service.search(workspace.id, "1.8")  # contains on the value of any attribute

    service.visualize(workspace.id, VISUALIZER_ID)

    assert ids(visualizer.received_graph) == ["n2"]
    assert visualizer.received_graph.edges() == []


def test_filter_value_is_converted_to_the_type_of_the_attribute(service, workspace, visualizer):
    service.filter(workspace.id, "birthday < 1990-01-01")  # date
    service.visualize(workspace.id, VISUALIZER_ID)
    assert ids(visualizer.received_graph) == ["n3"]

    service.reset(workspace.id)
    service.filter(workspace.id, "height >= 1.72")  # float
    service.visualize(workspace.id, VISUALIZER_ID)
    assert sorted(ids(visualizer.received_graph)) == ["n2", "n3"]


def test_search_without_results_still_reaches_the_visualizer(service, workspace, visualizer):
    service.search(workspace.id, "no such text")

    html = service.visualize(workspace.id, VISUALIZER_ID)

    assert html == StubVisualizerPlugin.HTML
    assert visualizer.received_graph.nodes() == []
    assert visualizer.received_graph.edges() == []


def test_successive_queries_each_reach_the_visualizer(service, workspace, visualizer):
    graph = workspace.source_graph

    service.visualize(workspace.id, VISUALIZER_ID)
    service.filter(workspace.id, "age > 28")
    g2 = workspace.current_graph()
    service.visualize(workspace.id, VISUALIZER_ID)
    service.filter(workspace.id, "age > 35")
    g3 = workspace.current_graph()
    service.visualize(workspace.id, VISUALIZER_ID)

    assert visualizer.render_count == 3
    assert visualizer.received_graph is g3
    assert ids(g2) == ["n1", "n3"]
    assert ids(g3) == ["n3"]
    assert len(graph.nodes()) == 3  # the original graph is not changed


def test_undo_and_reset_send_the_earlier_graphs_to_the_visualizer(service, workspace, visualizer):
    service.filter(workspace.id, "age > 28")
    g2 = workspace.current_graph()
    service.search(workspace.id, "jova")

    service.undo(workspace.id)
    service.visualize(workspace.id, VISUALIZER_ID)
    assert visualizer.received_graph is g2

    service.reset(workspace.id)
    service.visualize(workspace.id, VISUALIZER_ID)
    assert visualizer.received_graph is workspace.source_graph
    assert ids(visualizer.received_graph) == ["n1", "n2", "n3"]


def test_failed_query_does_not_change_what_the_visualizer_gets(service, workspace, visualizer):
    service.filter(workspace.id, "age > 28")
    before = workspace.current_graph()

    with pytest.raises(FilterTypeError):
        service.filter(workspace.id, "age > abc")
    with pytest.raises(InvalidQueryError):
        service.filter(workspace.id, "age = 30")
    with pytest.raises(InvalidQueryError):
        service.search(workspace.id, "   ")
    service.visualize(workspace.id, VISUALIZER_ID)

    assert visualizer.received_graph is before
    assert ids(visualizer.received_graph) == ["n1", "n3"]


#6. the whole path through the service: data source -> workspace -> visualizer
def test_service_lists_the_plugins_found_by_the_platform(service, data_source, visualizer):
    assert service.list_data_sources() == [data_source]
    assert service.list_visualizers() == [visualizer]


def test_service_passes_the_parameters_to_the_data_source(service, data_source):
    workspace = service.create_workspace(DATA_SOURCE_ID, {"name_prefix": "#"})

    assert data_source.load_count == 1
    assert data_source.received_params == {"name_prefix": "#"}
    assert workspace.parameters == {"name_prefix": "#"}
    assert [n.get_attribute("name") for n in workspace.source_graph.nodes()] == [
        "#Ana",
        "#Pera",
        "#Jova",
    ]


def test_service_sends_the_loaded_graph_to_the_visualizer(service, workspace, visualizer):
    html = service.visualize(workspace.id, VISUALIZER_ID)

    assert html == StubVisualizerPlugin.HTML
    assert visualizer.received_graph is workspace.source_graph
    assert ids(visualizer.received_graph) == ["n1", "n2", "n3"]
    assert visualizer.received_graph.has_cycle()


def test_service_can_use_several_visualizers_for_one_workspace(registry, service, workspace):
    class SecondVisualizer(StubVisualizerPlugin):
        def identifier(self) -> str:
            return "second-visualizer"

        def render(self, graph: Graph) -> str:
            super().render(graph)
            return "<p>second</p>"

    second = SecondVisualizer()
    registry.register_visualizer(second)
    service.filter(workspace.id, "age > 28")

    first_html = service.visualize(workspace.id, VISUALIZER_ID)
    second_html = service.visualize(workspace.id, "second-visualizer")

    assert first_html == StubVisualizerPlugin.HTML
    assert second_html == "<p>second</p>"
    assert second.received_graph is workspace.current_graph()


def test_workspaces_are_independent(service, visualizer):
    first = service.create_workspace(DATA_SOURCE_ID, {})
    second = service.create_workspace(DATA_SOURCE_ID, {})

    service.filter(first.id, "age > 28")
    service.visualize(second.id, VISUALIZER_ID)

    assert ids(first.current_graph()) == ["n1", "n3"]
    assert ids(second.current_graph()) == ["n1", "n2", "n3"]
    assert ids(visualizer.received_graph) == ["n1", "n2", "n3"]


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


def test_service_reports_an_unknown_data_source(service):
    with pytest.raises(PluginNotFoundError, match="json-data-source"):
        service.create_workspace("json-data-source", {})

    assert service.list_workspaces() == []


def test_service_reports_an_unknown_visualizer(service, workspace):
    with pytest.raises(PluginNotFoundError, match="block-visualizer"):
        service.visualize(workspace.id, "block-visualizer")

    assert service.get_workspace(workspace.id) is workspace  # the workspace is still there


def test_invalid_parameters_do_not_create_a_workspace(service, data_source):
    with pytest.raises(InvalidParameterError, match="unknown"):
        service.create_workspace(DATA_SOURCE_ID, {"unknown": "x"})

    assert data_source.load_count == 1  # the call reached the plugin
    assert service.list_workspaces() == []

    workspace = service.create_workspace(DATA_SOURCE_ID, {})  # the service still works
    assert service.list_workspaces() == [workspace]