from datetime import date

import pytest

from api.model import Edge, Graph, Node
from core.exceptions import FilterTypeError, InvalidQueryError
from core.filter_query import FilterQuery
from core.search_query import SearchQuery


@pytest.fixture
def graph():
    g = Graph(directed=True)
    alice = Node("1", {"name": "Alice", "years": 30, "height": 1.75, "joined": date(2024, 3, 15)})
    bob = Node("2", {"name": "Bob", "years": 9, "height": 1.80, "joined": date(2023, 12, 1)})
    carol = Node("3", {"name": "Carol", "years": 100, "height": 1.60, "joined": date(2024, 11, 30)})
    dave = Node("4", {"name": "Dave"})  # has no years / height / joined
    for node in (alice, bob, carol, dave):
        g.add_node(node)
    g.add_edge(Edge("e1", alice, bob))
    g.add_edge(Edge("e2", alice, carol))
    g.add_edge(Edge("e3", bob, carol))
    g.add_edge(Edge("e4", carol, dave))
    return g


def run(expression, graph):
    return FilterQuery.parse(expression).apply(graph)


def ids(g):
    return sorted(n.id for n in g.nodes())


# ------------------------------------------------------- comparators / types

@pytest.mark.parametrize(
    "expression, expected",
    [
        ("years == 30", ["1"]),
        ("years != 30", ["2", "3"]),
        ("years > 30", ["3"]),
        ("years >= 30", ["1", "3"]),
        ("years < 30", ["2"]),
        ("years <= 30", ["1", "2"]),
    ],
)
def test_all_comparators_on_int_attribute(graph, expression, expected):
    assert ids(run(expression, graph)) == expected


def test_numbers_are_compared_numerically_not_as_text(graph):
    # as text "100" < "30" < "9", numerically 9 < 30 < 100
    assert ids(run("years > 9", graph)) == ["1", "3"]
    assert ids(run("years < 100", graph)) == ["1", "2"]


def test_float_attribute_is_compared_numerically(graph):
    assert ids(run("height >= 1.75", graph)) == ["1", "2"]
    assert ids(run("height < 1.7", graph)) == ["3"]


def test_float_attribute_accepts_integer_value(graph):
    assert ids(run("height > 2", graph)) == []
    assert ids(run("height > 1", graph)) == ["1", "2", "3"]


def test_dates_are_compared_chronologically(graph):
    assert ids(run("joined > 2024-01-01", graph)) == ["1", "3"]
    assert ids(run("joined <= 2023-12-01", graph)) == ["2"]
    assert ids(run("joined == 2024-03-15", graph)) == ["1"]


def test_strings_are_compared_as_text(graph):
    assert ids(run("name == Bob", graph)) == ["2"]
    assert ids(run("name > Bob", graph)) == ["3", "4"]


def test_string_equality_is_case_sensitive(graph):
    assert ids(run("name == bob", graph)) == []


def test_quoted_value(graph):
    assert ids(run('name == "Alice"', graph)) == ["1"]


# ------------------------------------------------- nodes without the attribute

def test_nodes_without_the_attribute_are_excluded(graph):
    assert "4" not in ids(run("years >= 0", graph))


def test_nodes_without_the_attribute_are_excluded_even_for_not_equal(graph):
    assert ids(run("years != 30", graph)) == ["2", "3"]


def test_unknown_attribute_returns_empty_graph(graph):
    result = run("nonexistent == 1", graph)
    assert result.nodes() == []
    assert result.edges() == []


# ----------------------------------------------------------------- the subgraph

def test_result_contains_only_edges_between_matching_nodes(graph):
    result = run("years >= 30", graph)  # nodes 1 and 3
    assert [e.id for e in result.edges()] == ["e2"]


def test_no_matches_returns_empty_graph(graph):
    result = run("years > 1000", graph)
    assert result.nodes() == []
    assert result.edges() == []


def test_returns_new_graph_and_leaves_original_untouched(graph):
    result = run("years == 30", graph)
    assert result is not graph
    assert len(graph.nodes()) == 4
    assert len(graph.edges()) == 4


def test_result_shares_node_objects_with_original(graph):
    assert run("years == 30", graph).get_node("1") is graph.get_node("1")


@pytest.mark.parametrize("directed", [True, False])
def test_result_keeps_directedness(directed):
    g = Graph(directed=directed)
    g.add_node(Node("1", {"years": 1}))
    assert run("years == 1", g).is_directed() is directed


def test_filter_on_empty_graph_returns_empty_graph():
    assert run("years > 1", Graph()).nodes() == []


# ------------------------------------------------------------ wrong value type

def test_wrong_value_type_for_all_nodes_raises(graph):
    with pytest.raises(FilterTypeError, match="years"):
        run("years > abc", graph)


def test_wrong_date_format_raises(graph):
    with pytest.raises(FilterTypeError, match="date"):
        run("joined > 15.03.2024", graph)


def test_filter_type_error_is_an_invalid_query_error(graph):
    with pytest.raises(InvalidQueryError):
        run("years > abc", graph)


def test_node_with_unconvertible_value_is_excluded_if_other_nodes_convert():
    g = Graph()
    g.add_node(Node("1", {"x": 30}))
    g.add_node(Node("2", {"x": date(2024, 1, 1)}))  # "25" is not a date -> does not match
    g.add_node(Node("3", {"x": 10}))
    assert ids(run("x > 25", g)) == ["1"]


# ------------------------------------------------------- successive application

def test_successive_filters(graph):
    first = run("years >= 30", graph)  # 1, 3
    second = FilterQuery.parse("joined > 2024-06-01").apply(first)
    assert ids(second) == ["3"]
    assert second.edges() == []


def test_search_then_filter_then_search(graph):
    searched = SearchQuery("a").apply(graph)  # every node matches (attribute name "name" contains "a")
    filtered = FilterQuery.parse("years > 50").apply(searched)
    assert ids(filtered) == ["3"]
    assert ids(SearchQuery("carol").apply(filtered)) == ["3"]