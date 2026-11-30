import pytest

from api.model import Edge, Graph, Node
from core.exceptions import FilterTypeError
from core.filter_query import FilterQuery
from core.search_query import SearchQuery
from core.workspace import Workspace


@pytest.fixture
def source():
    g = Graph(directed=True)
    alice = Node("1", {"name": "Alice", "city": "Belgrade", "years": 30})
    bob = Node("2", {"name": "Bob", "city": "Novi Sad", "years": 25})
    carol = Node("3", {"name": "Carol", "city": "Belgrade", "years": 40})
    dave = Node("4", {"name": "Dave", "city": "Belgrade", "years": 20})
    for node in (alice, bob, carol, dave):
        g.add_node(node)
    g.add_edge(Edge("e1", alice, bob))
    g.add_edge(Edge("e2", alice, carol))
    g.add_edge(Edge("e3", carol, dave))
    g.add_edge(Edge("e4", bob, dave))
    return g


@pytest.fixture
def workspace(source):
    return Workspace("w1", "json", {"path": "data.json"}, source)


def ids(g):
    return sorted(n.id for n in g.nodes())


def edge_ids(g):
    return sorted(e.id for e in g.edges())


# ------------------------------------------------------------------ the start

def test_new_workspace_shows_the_source_graph(workspace, source):
    assert workspace.current_graph() is source
    assert workspace.source_graph is source
    assert workspace.queries == ()


def test_workspace_keeps_its_data_source_info(workspace):
    assert workspace.id == "w1"
    assert workspace.data_source_id == "json"
    assert workspace.parameters == {"path": "data.json"}


def test_parameters_are_copied():
    params = {"path": "a.json"}
    ws = Workspace("w", "json", params, Graph())
    params["path"] = "changed"
    assert ws.parameters == {"path": "a.json"}


# ------------------------------------------------------- successive operations

def test_apply_returns_and_stores_the_new_current_graph(workspace):
    result = workspace.apply(SearchQuery("belgrade"))
    assert result is workspace.current_graph()
    assert ids(result) == ["1", "3", "4"]


def test_search_then_filter_then_search(workspace):
    g2 = workspace.apply(SearchQuery("belgrade"))            # G1 -> G2
    g3 = workspace.apply(FilterQuery.parse("years >= 30"))   # G2 -> G3
    g4 = workspace.apply(SearchQuery("carol"))               # G3 -> G4
    assert ids(g2) == ["1", "3", "4"]
    assert ids(g3) == ["1", "3"]
    assert ids(g4) == ["3"]
    assert workspace.current_graph() is g4


def test_every_operation_works_on_the_previous_result_not_on_the_source(workspace):
    workspace.apply(SearchQuery("belgrade"))  # Bob is gone
    result = workspace.apply(SearchQuery("bob"))
    assert result.nodes() == []


def test_edges_between_remaining_nodes_are_kept_through_the_chain(workspace):
    workspace.apply(SearchQuery("belgrade"))  # 1, 3, 4
    assert edge_ids(workspace.current_graph()) == ["e2", "e3"]
    workspace.apply(FilterQuery.parse("years >= 30"))  # 1, 3
    assert edge_ids(workspace.current_graph()) == ["e2"]


def test_queries_are_listed_in_the_order_of_application(workspace):
    search = SearchQuery("belgrade")
    flt = FilterQuery.parse("years > 20")
    workspace.apply(search)
    workspace.apply(flt)
    assert workspace.queries == (search, flt)


def test_empty_result_can_be_operated_on_further(workspace):
    workspace.apply(SearchQuery("does-not-exist"))
    result = workspace.apply(FilterQuery.parse("years > 1"))
    assert result.nodes() == []


# ---------------------------------------------------------- original untouched

def test_source_graph_is_untouched_by_operations(workspace, source):
    workspace.apply(SearchQuery("belgrade"))
    workspace.apply(FilterQuery.parse("years >= 30"))
    assert workspace.source_graph is source
    assert ids(source) == ["1", "2", "3", "4"]
    assert edge_ids(source) == ["e1", "e2", "e3", "e4"]


def test_queries_property_cannot_change_the_workspace(workspace):
    workspace.apply(SearchQuery("belgrade"))
    assert isinstance(workspace.queries, tuple)


def test_two_workspaces_on_the_same_source_are_independent(source):
    first = Workspace("a", "json", {}, source)
    second = Workspace("b", "json", {}, source)
    first.apply(SearchQuery("bob"))
    assert ids(first.current_graph()) == ["2"]
    assert second.current_graph() is source
    assert second.queries == ()


# ----------------------------------------------------------------------- reset

def test_reset_returns_the_original_graph(workspace, source):
    workspace.apply(SearchQuery("belgrade"))
    workspace.apply(FilterQuery.parse("years >= 30"))
    assert workspace.reset() is source
    assert workspace.current_graph() is source
    assert workspace.queries == ()


def test_reset_without_queries_does_nothing(workspace, source):
    assert workspace.reset() is source


def test_operations_work_again_after_reset(workspace):
    workspace.apply(SearchQuery("bob"))
    workspace.reset()
    result = workspace.apply(SearchQuery("carol"))
    assert ids(result) == ["3"]
    assert len(workspace.queries) == 1


# ------------------------------------------------------------------------ undo

def test_undo_goes_one_step_back(workspace):
    g2 = workspace.apply(SearchQuery("belgrade"))
    workspace.apply(FilterQuery.parse("years >= 30"))
    assert workspace.undo() is g2
    assert len(workspace.queries) == 1


def test_undo_all_the_way_back_to_the_source(workspace, source):
    workspace.apply(SearchQuery("belgrade"))
    workspace.apply(FilterQuery.parse("years >= 30"))
    workspace.undo()
    assert workspace.undo() is source
    assert workspace.queries == ()


def test_undo_without_queries_does_nothing(workspace, source):
    assert workspace.undo() is source
    assert workspace.undo() is source


# ---------------------------------------------------------------------- errors

def test_failed_query_leaves_the_workspace_unchanged(workspace):
    g2 = workspace.apply(SearchQuery("belgrade"))
    with pytest.raises(FilterTypeError):
        workspace.apply(FilterQuery.parse("years > abc"))
    assert workspace.current_graph() is g2
    assert len(workspace.queries) == 1