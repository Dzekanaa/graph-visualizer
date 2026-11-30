"""Directed and undirected graphs: construction, access, neighbors, errors."""

import pytest

from api.exceptions import (
    DuplicateIdError,
    EdgeNotFoundError,
    GraphError,
    NodeNotFoundError,
)
from api.model import Edge, Graph, Node


@pytest.fixture
def directed():
    """a -> b -> c"""
    g = Graph(directed=True)
    a, b, c = Node("a"), Node("b"), Node("c")
    for node in (a, b, c):
        g.add_node(node)
    g.add_edge(Edge("ab", a, b))
    g.add_edge(Edge("bc", b, c))
    return g


@pytest.fixture
def undirected():
    """a - b - c"""
    g = Graph(directed=False)
    a, b, c = Node("a"), Node("b"), Node("c")
    for node in (a, b, c):
        g.add_node(node)
    g.add_edge(Edge("ab", a, b))
    g.add_edge(Edge("bc", b, c))
    return g


def ids(nodes):
    return [n.id for n in nodes]


# ------------------------------------------------------------ directedness
def test_graph_is_directed_by_default():
    assert Graph().is_directed() is True


def test_directed_flag_is_kept():
    assert Graph(directed=True).is_directed() is True
    assert Graph(directed=False).is_directed() is False


def test_empty_graph_has_no_nodes_or_edges():
    g = Graph()
    assert g.nodes() == []
    assert g.edges() == []


def test_edge_keeps_source_and_target_in_directed_graph(directed):
    edge = directed.get_edge("ab")
    assert edge.source.id == "a"
    assert edge.target.id == "b"


# --------------------------------------------------------------- neighbors
def test_directed_neighbors_follow_edge_direction(directed):
    assert ids(directed.neighbors("a")) == ["b"]
    assert ids(directed.neighbors("b")) == ["c"]
    assert directed.neighbors("c") == []


def test_undirected_neighbors_ignore_edge_direction(undirected):
    assert ids(undirected.neighbors("a")) == ["b"]
    assert sorted(ids(undirected.neighbors("b"))) == ["a", "c"]
    assert ids(undirected.neighbors("c")) == ["b"]


def test_neighbors_have_no_duplicates_for_parallel_edges():
    g = Graph(directed=True)
    a, b = Node("a"), Node("b")
    g.add_node(a)
    g.add_node(b)
    g.add_edge(Edge("e1", a, b))
    g.add_edge(Edge("e2", a, b))
    assert ids(g.neighbors("a")) == ["b"]


def test_node_with_self_loop_is_its_own_neighbor():
    g = Graph(directed=True)
    a = Node("a")
    g.add_node(a)
    g.add_edge(Edge("loop", a, a))
    assert ids(g.neighbors("a")) == ["a"]


def test_neighbors_of_unknown_node_raises(directed):
    with pytest.raises(NodeNotFoundError):
        directed.neighbors("zzz")


# ------------------------------------------------------------ add and get
def test_add_and_get_node():
    g = Graph()
    node = Node("a")
    g.add_node(node)
    assert g.get_node("a") is node
    assert g.nodes() == [node]


def test_add_and_get_edge(directed):
    assert directed.get_edge("ab").id == "ab"
    assert [e.id for e in directed.edges()] == ["ab", "bc"]


def test_nodes_and_edges_return_copies(directed):
    directed.nodes().clear()
    directed.edges().clear()
    assert len(directed.nodes()) == 3
    assert len(directed.edges()) == 2


def test_multiple_edges_between_same_nodes_are_allowed():
    g = Graph()
    a, b = Node("a"), Node("b")
    g.add_node(a)
    g.add_node(b)
    g.add_edge(Edge("e1", a, b))
    g.add_edge(Edge("e2", a, b))
    assert len(g.edges()) == 2


# ----------------------------------------------------------------- errors
def test_duplicate_node_id_raises():
    g = Graph()
    g.add_node(Node("a"))
    with pytest.raises(DuplicateIdError):
        g.add_node(Node("a"))


def test_duplicate_edge_id_raises(directed):
    a, b = directed.get_node("a"), directed.get_node("b")
    with pytest.raises(DuplicateIdError):
        directed.add_edge(Edge("ab", a, b))


def test_edge_with_endpoint_outside_graph_raises():
    g = Graph()
    a = Node("a")
    g.add_node(a)
    with pytest.raises(NodeNotFoundError):
        g.add_edge(Edge("e", a, Node("outsider")))


def test_edge_with_equal_id_but_different_node_object_raises():
    g = Graph()
    a = Node("a")
    g.add_node(a)
    with pytest.raises(NodeNotFoundError):
        g.add_edge(Edge("e", a, Node("a")))


def test_rejected_edge_is_not_added():
    g = Graph()
    a = Node("a")
    g.add_node(a)
    with pytest.raises(NodeNotFoundError):
        g.add_edge(Edge("e", a, Node("outsider")))
    assert g.edges() == []


def test_get_missing_node_raises(directed):
    with pytest.raises(NodeNotFoundError):
        directed.get_node("zzz")


def test_get_missing_edge_raises(directed):
    with pytest.raises(EdgeNotFoundError):
        directed.get_edge("zzz")


@pytest.mark.parametrize(
    "error", [DuplicateIdError, NodeNotFoundError, EdgeNotFoundError]
)
def test_graph_errors_share_a_base_class(error):
    assert issubclass(error, GraphError)
