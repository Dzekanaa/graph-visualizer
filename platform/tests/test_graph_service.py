import ast
from pathlib import Path

import pytest

import core
from core.exceptions import FilterTypeError, InvalidQueryError, WorkspaceNotFoundError
from core.graph_service import GraphService
from tests.stubs import StubDataSourcePlugin, StubRegistry, StubVisualizerPlugin


@pytest.fixture
def source():
    return StubDataSourcePlugin()


@pytest.fixture
def visualizer():
    return StubVisualizerPlugin("<svg>graph</svg>")


@pytest.fixture
def service(source, visualizer):
    return GraphService(StubRegistry([source], [visualizer]))


@pytest.fixture
def workspace(service):
    return service.create_workspace("stub-data-source", {"path": "data.json"})


def ids(graph):
    return sorted(n.id for n in graph.nodes())


# -------------------------------------------------------------------- plugins

def test_lists_plugins_from_the_registry(service, source, visualizer):
    assert service.list_data_sources() == [source]
    assert service.list_visualizers() == [visualizer]


# ----------------------------------------------------- loading through plugin

def test_create_workspace_loads_the_graph_through_the_data_source_plugin(service, source):
    workspace = service.create_workspace("stub-data-source", {"path": "data.json"})
    assert source.load_called
    assert source.load_count == 1
    assert source.received_params == {"path": "data.json"}
    assert workspace.source_graph is source.graph_to_return
    assert workspace.current_graph() is source.graph_to_return


def test_workspace_remembers_its_data_source_and_parameters(workspace):
    assert workspace.data_source_id == "stub-data-source"
    assert workspace.parameters == {"path": "data.json"}


def test_created_workspace_is_stored(service, workspace):
    assert service.get_workspace(workspace.id) is workspace
    assert service.list_workspaces() == [workspace]


def test_several_workspaces_can_exist(service):
    first = service.create_workspace("stub-data-source", {})
    second = service.create_workspace("stub-data-source", {})
    assert first.id != second.id
    assert service.list_workspaces() == [first, second]


def test_remove_workspace(service, workspace):
    service.remove_workspace(workspace.id)
    assert service.list_workspaces() == []
    with pytest.raises(WorkspaceNotFoundError):
        service.get_workspace(workspace.id)


# --------------------------------------------------------------- visualizing

def test_visualize_returns_the_html_of_the_visualizer(service, workspace, visualizer):
    assert service.visualize(workspace.id, "stub-visualizer") == "<svg>graph</svg>"
    assert visualizer.render_count == 1


def test_visualize_sends_the_current_graph(service, workspace, visualizer):
    service.visualize(workspace.id, "stub-visualizer")
    assert visualizer.received_graph is workspace.source_graph


def test_visualize_sends_the_subgraph_after_search(service, workspace, visualizer):
    service.search(workspace.id, "ana")
    service.visualize(workspace.id, "stub-visualizer")
    assert ids(visualizer.received_graph) == ["n1"]
    assert visualizer.received_graph is workspace.current_graph()


def test_visualize_unknown_workspace_raises(service):
    with pytest.raises(WorkspaceNotFoundError):
        service.visualize("missing", "stub-visualizer")


# ------------------------------------------------------------ search / filter

def test_search_creates_a_subgraph(service, workspace):
    result = service.search(workspace.id, "jova")
    assert result is workspace
    assert ids(workspace.current_graph()) == ["n3"]


def test_search_is_case_insensitive(service, workspace):
    service.search(workspace.id, "PERA")
    assert ids(workspace.current_graph()) == ["n2"]


def test_empty_search_raises_and_changes_nothing(service, workspace):
    with pytest.raises(InvalidQueryError):
        service.search(workspace.id, "   ")
    assert workspace.queries == ()
    assert workspace.current_graph() is workspace.source_graph


def test_filter_creates_a_subgraph(service, workspace):
    service.filter(workspace.id, "age >= 30")
    assert ids(workspace.current_graph()) == ["n1", "n3"]


def test_filter_compares_dates_chronologically(service, workspace):
    service.filter(workspace.id, "joined > 2020-01-01")
    assert ids(workspace.current_graph()) == ["n1", "n2"]


@pytest.mark.parametrize("expression", ["age >", "age = 30", "just text"])
def test_invalid_filter_raises(service, workspace, expression):
    with pytest.raises(InvalidQueryError):
        service.filter(workspace.id, expression)
    assert workspace.queries == ()


def test_filter_with_wrong_value_type_raises(service, workspace):
    with pytest.raises(FilterTypeError):
        service.filter(workspace.id, "age > abc")
    assert workspace.current_graph() is workspace.source_graph


def test_search_and_filter_on_unknown_workspace_raise(service):
    with pytest.raises(WorkspaceNotFoundError):
        service.search("missing", "x")
    with pytest.raises(WorkspaceNotFoundError):
        service.filter("missing", "age > 1")


def test_successive_operations_undo_and_reset(service, workspace, source):
    service.search(workspace.id, "a")              # Ana, Pera, Jova (attribute "name" contains "a")
    service.filter(workspace.id, "age >= 30")      # Ana, Jova
    service.filter(workspace.id, "age > 35")       # Jova
    assert ids(workspace.current_graph()) == ["n3"]

    service.undo(workspace.id)
    assert ids(workspace.current_graph()) == ["n1", "n3"]

    service.reset(workspace.id)
    assert workspace.current_graph() is source.graph_to_return
    assert workspace.queries == ()


def test_original_graph_is_untouched(service, workspace, source):
    service.search(workspace.id, "ana")
    service.filter(workspace.id, "age > 100")
    assert ids(source.graph_to_return) == ["n1", "n2", "n3"]
    assert len(source.graph_to_return.edges()) == 3


def test_workspaces_do_not_influence_each_other(service):
    first = service.create_workspace("stub-data-source", {})
    second = service.create_workspace("stub-data-source", {})
    service.search(first.id, "ana")
    assert ids(first.current_graph()) == ["n1"]
    assert second.current_graph() is second.source_graph


# ------------------------------------------------------ framework independence

@pytest.mark.parametrize("path", sorted(Path(core.__file__).parent.glob("*.py")), ids=lambda p: p.name)
def test_platform_does_not_import_a_web_framework(path):
    imported = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert not imported & {"django", "flask", "fastapi", "starlette"}