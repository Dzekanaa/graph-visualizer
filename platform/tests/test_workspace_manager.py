import pytest

from api.model import Graph
from core.exceptions import WorkspaceNotFoundError
from core.workspace_manager import WorkspaceManager


@pytest.fixture
def manager():
    return WorkspaceManager()


def test_create_returns_a_workspace_around_the_graph(manager):
    graph = Graph()
    workspace = manager.create("json", {"path": "a.json"}, graph)
    assert workspace.data_source_id == "json"
    assert workspace.parameters == {"path": "a.json"}
    assert workspace.source_graph is graph
    assert workspace.current_graph() is graph


def test_every_workspace_gets_a_unique_id(manager):
    ids = {manager.create("json", {}, Graph()).id for _ in range(20)}
    assert len(ids) == 20


def test_get_returns_the_same_workspace(manager):
    workspace = manager.create("json", {}, Graph())
    assert manager.get(workspace.id) is workspace


def test_get_unknown_workspace_raises(manager):
    with pytest.raises(WorkspaceNotFoundError):
        manager.get("missing")


def test_all_lists_workspaces_in_creation_order(manager):
    first = manager.create("a", {}, Graph())
    second = manager.create("b", {}, Graph())
    assert manager.all() == [first, second]


def test_remove(manager):
    workspace = manager.create("json", {}, Graph())
    manager.remove(workspace.id)
    assert manager.all() == []
    with pytest.raises(WorkspaceNotFoundError):
        manager.get(workspace.id)


def test_remove_unknown_workspace_raises(manager):
    with pytest.raises(WorkspaceNotFoundError):
        manager.remove("missing")