# Use simple Stub/Fake objects -> waiting for api.

from datetime import date

import pytest

from core.exceptions import InvalidQueryError
from core.graph_query import GraphQuery
from core.search_query import SearchQuery

# TODO(api): replace with real classes
# from api.model import Graph, Node, Edge


class FakeNode:
    def __init__(self, node_id, **attributes):
        self.id = node_id
        self.attributes = attributes


class FakeEdge:
    def __init__(self, edge_id, source, target):
        self.id = edge_id
        self.source = source
        self.target = target


class FakeGraph:
    def __init__(self, nodes, edges=()):
        self._nodes = list(nodes)
        self._edges = list(edges)

    def nodes(self):
        return list(self._nodes)

    def edges(self):
        return list(self._edges)

    def subgraph(self, nodes):
        kept = list(nodes)
        kept_ids = {n.id for n in kept}
        edges = [
            e for e in self._edges
            if e.source.id in kept_ids and e.target.id in kept_ids
        ]
        return FakeGraph(kept, edges)


@pytest.fixture
def graph():
    alice = FakeNode("1", name="Alice", city="Belgrade", years=30)
    bob = FakeNode("2", name="Bob", city="Novi Sad", years=25)
    carol = FakeNode("3", name="Carol", city="Belgrade", joined=date(2024, 3, 15))
    edges = [
        FakeEdge("e1", alice, bob),
        FakeEdge("e2", alice, carol),
        FakeEdge("e3", bob, carol),
    ]
    return FakeGraph([alice, bob, carol], edges)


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
