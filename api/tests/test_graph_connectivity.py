"""Connected and disconnected graphs."""

import pytest

from api.model import Edge, Graph, Node


def build(directed, node_ids, edges):
    g = Graph(directed=directed)
    nodes = {nid: Node(nid) for nid in node_ids}
    for node in nodes.values():
        g.add_node(node)
    for edge_id, source, target in edges:
        g.add_edge(Edge(edge_id, nodes[source], nodes[target]))
    return g


@pytest.mark.parametrize("directed", [True, False])
def test_empty_graph_is_connected(directed):
    assert Graph(directed=directed).is_connected() is True


@pytest.mark.parametrize("directed", [True, False])
def test_single_node_is_connected(directed):
    assert build(directed, "a", []).is_connected() is True


@pytest.mark.parametrize("directed", [True, False])
def test_two_isolated_nodes_are_disconnected(directed):
    assert build(directed, "ab", []).is_connected() is False


@pytest.mark.parametrize("directed", [True, False])
def test_chain_is_connected(directed):
    g = build(directed, "abc", [("1", "a", "b"), ("2", "b", "c")])
    assert g.is_connected() is True


@pytest.mark.parametrize("directed", [True, False])
def test_two_components_are_disconnected(directed):
    g = build(directed, "abcd", [("1", "a", "b"), ("2", "c", "d")])
    assert g.is_connected() is False


@pytest.mark.parametrize("directed", [True, False])
def test_isolated_node_next_to_a_component_is_disconnected(directed):
    g = build(directed, "abc", [("1", "a", "b")])
    assert g.is_connected() is False


def test_directed_graph_is_weakly_connected():
    # a -> b <- c: no directed path between a and c, but still one component.
    g = build(True, "abc", [("1", "a", "b"), ("2", "c", "b")])
    assert g.is_connected() is True


def test_adding_a_bridging_edge_connects_components():
    g = build(False, "abcd", [("1", "a", "b"), ("2", "c", "d")])
    assert g.is_connected() is False
    g.add_edge(Edge("bridge", g.get_node("b"), g.get_node("c")))
    assert g.is_connected() is True


def test_removing_the_middle_node_disconnects_the_graph():
    g = build(False, "abc", [("1", "a", "b"), ("2", "b", "c")])
    assert g.is_connected() is True
    g.remove_node("b")
    assert g.is_connected() is False


def test_self_loop_does_not_connect_other_nodes():
    g = build(False, "ab", [("loop", "a", "a")])
    assert g.is_connected() is False


def test_disconnected_graph_can_still_be_cyclic():
    g = build(
        True,
        "abc",
        [("1", "a", "b"), ("2", "b", "a")],
    )
    assert g.is_connected() is False
    assert g.has_cycle() is True
