"""Removing nodes and edges."""

import pytest

from api.exceptions import EdgeNotFoundError, NodeNotFoundError
from api.model import Edge, Graph, Node


@pytest.fixture
def graph():
    """a -> b, b -> c, c -> a, b -> b (self-loop), d isolated."""
    g = Graph(directed=True)
    a, b, c, d = Node("a"), Node("b"), Node("c"), Node("d")
    for node in (a, b, c, d):
        g.add_node(node)
    g.add_edge(Edge("ab", a, b))
    g.add_edge(Edge("bc", b, c))
    g.add_edge(Edge("ca", c, a))
    g.add_edge(Edge("bb", b, b))
    return g


def edge_ids(g):
    return sorted(e.id for e in g.edges())


# ------------------------------------------------------------ remove node
def test_remove_node_removes_it_from_the_graph(graph):
    graph.remove_node("d")
    assert sorted(n.id for n in graph.nodes()) == ["a", "b", "c"]
    with pytest.raises(NodeNotFoundError):
        graph.get_node("d")


def test_remove_node_removes_incoming_outgoing_and_self_loop_edges(graph):
    graph.remove_node("b")  # ab (in), bc (out), bb (self-loop)
    assert edge_ids(graph) == ["ca"]


def test_remove_node_keeps_unrelated_edges_and_nodes(graph):
    graph.remove_node("a")
    assert edge_ids(graph) == ["bb", "bc"]
    assert sorted(n.id for n in graph.nodes()) == ["b", "c", "d"]


def test_remove_isolated_node_changes_no_edges(graph):
    before = edge_ids(graph)
    graph.remove_node("d")
    assert edge_ids(graph) == before


def test_remove_missing_node_raises(graph):
    with pytest.raises(NodeNotFoundError):
        graph.remove_node("zzz")


def test_removed_node_id_can_be_added_again(graph):
    graph.remove_node("d")
    graph.add_node(Node("d"))
    assert graph.get_node("d").id == "d"


def test_removed_node_no_longer_appears_as_neighbor(graph):
    graph.remove_node("b")
    assert graph.neighbors("a") == []


def test_remove_node_in_undirected_graph_removes_its_edges():
    g = Graph(directed=False)
    a, b, c = Node("a"), Node("b"), Node("c")
    for node in (a, b, c):
        g.add_node(node)
    g.add_edge(Edge("ab", a, b))
    g.add_edge(Edge("bc", b, c))
    g.remove_node("b")
    assert g.edges() == []
    assert sorted(n.id for n in g.nodes()) == ["a", "c"]


# ------------------------------------------------------------ remove edge
def test_remove_edge_removes_only_that_edge(graph):
    graph.remove_edge("ab")
    assert edge_ids(graph) == ["bb", "bc", "ca"]
    with pytest.raises(EdgeNotFoundError):
        graph.get_edge("ab")


def test_remove_edge_keeps_its_endpoint_nodes(graph):
    graph.remove_edge("ab")
    assert graph.get_node("a") is not None
    assert graph.get_node("b") is not None
    assert len(graph.nodes()) == 4


def test_remove_one_of_parallel_edges_keeps_the_other():
    g = Graph()
    a, b = Node("a"), Node("b")
    g.add_node(a)
    g.add_node(b)
    g.add_edge(Edge("e1", a, b))
    g.add_edge(Edge("e2", a, b))
    g.remove_edge("e1")
    assert [e.id for e in g.edges()] == ["e2"]


def test_remove_missing_edge_raises(graph):
    with pytest.raises(EdgeNotFoundError):
        graph.remove_edge("zzz")


def test_removed_edge_id_can_be_added_again(graph):
    graph.remove_edge("ab")
    graph.add_edge(Edge("ab", graph.get_node("a"), graph.get_node("b")))
    assert graph.get_edge("ab").target.id == "b"
