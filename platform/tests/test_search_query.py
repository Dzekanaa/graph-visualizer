from datetime import date

import pytest

from api.model import Edge, Graph, Node
from core.exceptions import InvalidQueryError
from core.graph_query import GraphQuery
from core.search_query import SearchQuery


@pytest.fixture
def graph():
    g = Graph(directed=True)
    alice = Node("1", {"name": "Alice", "city": "Belgrade", "years": 30})
    bob = Node("2", {"name": "Bob", "city": "Novi Sad", "years": 25})
    carol = Node("3", {"name": "Carol", "city": "Belgrade", "joined": date(2024, 3, 15)})
    for node in (alice, bob, carol):
        g.add_node(node)
    g.add_edge(Edge("e1", alice, bob))
    g.add_edge(Edge("e2", alice, carol))
    g.add_edge(Edge("e3", bob, carol))
    return g


def ids(g):
    return sorted(n.id for n in g.nodes())


def test_matches_attribute_value(graph):
    assert ids(SearchQuery("belgrade").apply(graph)) == ["1", "3"]


def test_matches_attribute_name(graph):
    assert ids(SearchQuery("joined").apply(graph)) == ["3"]
    assert ids(SearchQuery("city").apply(graph)) == ["1", "2", "3"]


def test_is_contains_not_equality(graph):
    assert ids(SearchQuery("lic").apply(graph)) == ["1"]


@pytest.mark.parametrize("text", ["BELGRADE", "belgrade", "BeLgRaDe"])
def test_case_insensitive_value(graph, text):
    assert ids(SearchQuery(text).apply(graph)) == ["1", "3"]


def test_case_insensitive_attribute_name(graph):
    assert ids(SearchQuery("CITY").apply(graph)) == ["1", "2", "3"]


def test_numeric_value_is_searchable(graph):
    assert ids(SearchQuery("25").apply(graph)) == ["2"]


def test_date_value_is_searchable_in_iso_format(graph):
    assert ids(SearchQuery("2024-03").apply(graph)) == ["3"]


def test_query_is_trimmed(graph):
    assert ids(SearchQuery("  bob  ").apply(graph)) == ["2"]


def test_node_id_is_not_searched(graph):
    assert ids(SearchQuery("e1").apply(graph)) == []


def test_result_contains_only_edges_between_matched_nodes(graph):
    result = SearchQuery("belgrade").apply(graph)
    assert [e.id for e in result.edges()] == ["e2"]


def test_result_shares_node_objects_with_original(graph):
    result = SearchQuery("bob").apply(graph)
    assert result.get_node("2") is graph.get_node("2")


@pytest.mark.parametrize("directed", [True, False])
def test_result_keeps_directedness(directed):
    g = Graph(directed=directed)
    g.add_node(Node("1", {"name": "Alice"}))
    assert SearchQuery("alice").apply(g).is_directed() is directed


def test_returns_new_graph_and_leaves_original_untouched(graph):
    result = SearchQuery("bob").apply(graph)
    assert result is not graph
    assert len(graph.nodes()) == 3
    assert len(graph.edges()) == 3


def test_no_results_returns_empty_graph(graph):
    result = SearchQuery("does-not-exist").apply(graph)
    assert result.nodes() == []
    assert result.edges() == []


@pytest.mark.parametrize("text", ["", "   ", "\t\n", None])
def test_empty_query_raises(text):
    with pytest.raises(InvalidQueryError):
        SearchQuery(text)


def test_search_on_empty_graph_returns_empty_graph():
    assert SearchQuery("x").apply(Graph()).nodes() == []


def test_successive_search_on_previous_result(graph):
    first = SearchQuery("belgrade").apply(graph)
    second = SearchQuery("carol").apply(first)
    assert ids(second) == ["3"]
    assert second.edges() == []


def test_search_query_is_a_graph_query():
    assert isinstance(SearchQuery("x"), GraphQuery)


def test_graph_query_is_abstract():
    with pytest.raises(TypeError):
        GraphQuery()