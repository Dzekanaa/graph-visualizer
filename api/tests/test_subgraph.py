"""Graph.subgraph()."""

import pytest

from api.exceptions import NodeNotFoundError
from api.model import Edge, Graph, Node


@pytest.fixture
def graph():
    """a -> b -> c -> d, plus a -> c and a self-loop on b."""
    g = Graph(directed=True)
    nodes = {nid: Node(nid, {"v": i}) for i, nid in enumerate("abcd")}
    for node in nodes.values():
        g.add_node(node)
    g.add_edge(Edge("ab", nodes["a"], nodes["b"]))
    g.add_edge(Edge("bc", nodes["b"], nodes["c"]))
    g.add_edge(Edge("cd", nodes["c"], nodes["d"]))
    g.add_edge(Edge("ac", nodes["a"], nodes["c"]))
    g.add_edge(Edge("bb", nodes["b"], nodes["b"]))
    return g


def node_ids(g):
    return [n.id for n in g.nodes()]


def edge_ids(g):
    return sorted(e.id for e in g.edges())


def test_subgraph_contains_only_the_selected_nodes(graph):
    sub = graph.subgraph([graph.get_node("a"), graph.get_node("b")])
    assert node_ids(sub) == ["a", "b"]


def test_subgraph_keeps_edges_between_selected_nodes_only(graph):
    sub = graph.subgraph([graph.get_node(x) for x in "abc"])
    assert edge_ids(sub) == ["ab", "ac", "bb", "bc"]  # "cd" dropped (d missing)


def test_subgraph_drops_edges_with_one_endpoint_outside(graph):
    sub = graph.subgraph([graph.get_node("a"), graph.get_node("d")])
    assert edge_ids(sub) == []


def test_subgraph_keeps_self_loops(graph):
    sub = graph.subgraph([graph.get_node("b")])
    assert edge_ids(sub) == ["bb"]


def test_subgraph_shares_node_objects_with_the_original(graph):
    a = graph.get_node("a")
    sub = graph.subgraph([a])
    assert sub.get_node("a") is a


def test_subgraph_shares_edge_objects_and_their_endpoints(graph):
    sub = graph.subgraph([graph.get_node("a"), graph.get_node("b")])
    edge = sub.get_edge("ab")
    assert edge is graph.get_edge("ab")
    assert edge.source is sub.get_node("a")
    assert edge.target is sub.get_node("b")


@pytest.mark.parametrize("directed", [True, False])
def test_subgraph_keeps_directedness(directed):
    g = Graph(directed=directed)
    a = Node("a")
    g.add_node(a)
    assert g.subgraph([a]).is_directed() is directed


def test_subgraph_does_not_modify_the_original(graph):
    graph.subgraph([graph.get_node("a")])
    assert node_ids(graph) == ["a", "b", "c", "d"]
    assert edge_ids(graph) == ["ab", "ac", "bb", "bc", "cd"]


def test_modifying_subgraph_structure_does_not_modify_the_original(graph):
    sub = graph.subgraph([graph.get_node(x) for x in "abc"])
    sub.remove_node("b")
    assert node_ids(sub) == ["a", "c"]
    assert node_ids(graph) == ["a", "b", "c", "d"]
    assert edge_ids(graph) == ["ab", "ac", "bb", "bc", "cd"]


def test_empty_selection_gives_empty_graph(graph):
    sub = graph.subgraph([])
    assert sub.nodes() == []
    assert sub.edges() == []


def test_subgraph_of_all_nodes_has_the_same_content(graph):
    sub = graph.subgraph(graph.nodes())
    assert node_ids(sub) == node_ids(graph)
    assert edge_ids(sub) == edge_ids(graph)


def test_subgraph_accepts_any_iterable(graph):
    sub = graph.subgraph(n for n in graph.nodes() if n.get_attribute("v") >= 2)
    assert node_ids(sub) == ["c", "d"]
    assert edge_ids(sub) == ["cd"]


def test_subgraph_ignores_duplicates_in_selection(graph):
    a = graph.get_node("a")
    sub = graph.subgraph([a, a, a])
    assert node_ids(sub) == ["a"]


def test_subgraph_keeps_original_node_order(graph):
    sub = graph.subgraph([graph.get_node("c"), graph.get_node("a")])
    assert node_ids(sub) == ["a", "c"]


def test_subgraph_keeps_parallel_edges():
    g = Graph()
    a, b = Node("a"), Node("b")
    g.add_node(a)
    g.add_node(b)
    g.add_edge(Edge("e1", a, b))
    g.add_edge(Edge("e2", a, b))
    assert edge_ids(g.subgraph([a, b])) == ["e1", "e2"]


def test_subgraph_of_undirected_graph():
    g = Graph(directed=False)
    a, b, c = Node("a"), Node("b"), Node("c")
    for node in (a, b, c):
        g.add_node(node)
    g.add_edge(Edge("ab", a, b))
    g.add_edge(Edge("bc", b, c))
    sub = g.subgraph([a, b])
    assert edge_ids(sub) == ["ab"]
    assert [n.id for n in sub.neighbors("a")] == ["b"]


def test_subgraph_can_be_disconnected_even_if_original_is_connected(graph):
    assert graph.is_connected() is True
    sub = graph.subgraph([graph.get_node("a"), graph.get_node("d")])
    assert sub.is_connected() is False


def test_node_from_another_graph_raises(graph):
    with pytest.raises(NodeNotFoundError):
        graph.subgraph([Node("a")])  # same id, different object
    with pytest.raises(NodeNotFoundError):
        graph.subgraph([Node("zzz")])


def test_subgraph_of_subgraph(graph):
    first = graph.subgraph([graph.get_node(x) for x in "abc"])
    second = first.subgraph([first.get_node("a"), first.get_node("b")])
    assert node_ids(second) == ["a", "b"]
    assert edge_ids(second) == ["ab", "bb"]  # self-loop on b is kept
