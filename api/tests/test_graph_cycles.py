"""Cyclic and acyclic graphs (including self-loops and A<->B)."""

import pytest

from api.model import Edge, Graph, Node


def build(directed, node_ids, edges):
    """edges: iterable of (edge_id, source_id, target_id)."""
    g = Graph(directed=directed)
    nodes = {nid: Node(nid) for nid in node_ids}
    for node in nodes.values():
        g.add_node(node)
    for edge_id, source, target in edges:
        g.add_edge(Edge(edge_id, nodes[source], nodes[target]))
    return g


# ---------------------------------------------------------------- directed
def test_empty_graph_has_no_cycle():
    assert Graph(directed=True).has_cycle() is False
    assert Graph(directed=False).has_cycle() is False


def test_directed_chain_has_no_cycle():
    g = build(True, "abc", [("1", "a", "b"), ("2", "b", "c")])
    assert g.has_cycle() is False


def test_directed_diamond_has_no_cycle():
    g = build(
        True,
        "abcd",
        [("1", "a", "b"), ("2", "a", "c"), ("3", "b", "d"), ("4", "c", "d")],
    )
    assert g.has_cycle() is False


def test_directed_triangle_has_cycle():
    g = build(True, "abc", [("1", "a", "b"), ("2", "b", "c"), ("3", "c", "a")])
    assert g.has_cycle() is True


def test_directed_two_node_cycle_a_to_b_and_back():
    g = build(True, "ab", [("1", "a", "b"), ("2", "b", "a")])
    assert g.has_cycle() is True


def test_directed_self_loop_is_a_cycle():
    g = build(True, "a", [("loop", "a", "a")])
    assert g.has_cycle() is True


def test_directed_cycle_in_one_component_of_disconnected_graph():
    g = build(
        True,
        "abcd",
        [("1", "a", "b"), ("2", "b", "a"), ("3", "c", "d")],
    )
    assert g.has_cycle() is True


def test_directed_parallel_edges_in_same_direction_are_not_a_cycle():
    g = build(True, "ab", [("1", "a", "b"), ("2", "a", "b")])
    assert g.has_cycle() is False


# -------------------------------------------------------------- undirected
def test_undirected_single_edge_is_not_a_cycle():
    g = build(False, "ab", [("1", "a", "b")])
    assert g.has_cycle() is False


def test_undirected_path_and_tree_have_no_cycle():
    path = build(False, "abc", [("1", "a", "b"), ("2", "b", "c")])
    tree = build(False, "abcd", [("1", "a", "b"), ("2", "a", "c"), ("3", "a", "d")])
    assert path.has_cycle() is False
    assert tree.has_cycle() is False


def test_undirected_triangle_has_cycle():
    g = build(False, "abc", [("1", "a", "b"), ("2", "b", "c"), ("3", "c", "a")])
    assert g.has_cycle() is True


def test_undirected_self_loop_is_a_cycle():
    g = build(False, "a", [("loop", "a", "a")])
    assert g.has_cycle() is True


def test_undirected_parallel_edges_are_a_cycle():
    g = build(False, "ab", [("1", "a", "b"), ("2", "a", "b")])
    assert g.has_cycle() is True


def test_undirected_a_to_b_and_back_is_a_cycle():
    g = build(False, "ab", [("1", "a", "b"), ("2", "b", "a")])
    assert g.has_cycle() is True


def test_undirected_cycle_in_one_component_of_disconnected_graph():
    g = build(
        False,
        "abcde",
        [("1", "a", "b"), ("2", "c", "d"), ("3", "d", "e"), ("4", "e", "c")],
    )
    assert g.has_cycle() is True


# ---------------------------------------------------------- after changes
@pytest.mark.parametrize("directed", [True, False])
def test_removing_an_edge_breaks_the_cycle(directed):
    g = build(directed, "abc", [("1", "a", "b"), ("2", "b", "c"), ("3", "c", "a")])
    assert g.has_cycle() is True
    g.remove_edge("3")
    assert g.has_cycle() is False


@pytest.mark.parametrize("directed", [True, False])
def test_removing_a_node_breaks_the_cycle(directed):
    g = build(directed, "abc", [("1", "a", "b"), ("2", "b", "c"), ("3", "c", "a")])
    g.remove_node("c")
    assert g.has_cycle() is False
