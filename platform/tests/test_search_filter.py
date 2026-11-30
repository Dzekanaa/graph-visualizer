# Search / filter tests organised by the checklist of the issue.
# Complements test_search_query.py, test_filter.py, test_filter_parser.py and test_workspace.py:
#   - the full comparator x type matrix (int, float, str, date)
#   - filter errors on the whole path (parse + apply)
#   - successive operations, undo and reset on a chain of queries
#   - directed / undirected and cyclic graphs
from datetime import date

import pytest

from api.model import Edge, Graph, Node
from core.comparator import Comparator
from core.exceptions import FilterTypeError, InvalidQueryError
from core.filter_query import FilterQuery
from core.search_query import SearchQuery
from core.workspace import Workspace


def ids(graph):
    return sorted(n.id for n in graph.nodes())


def edge_ids(graph):
    return sorted(e.id for e in graph.edges())


def run(expression, graph):
    return FilterQuery.parse(expression).apply(graph)


# ============================================================ search

@pytest.fixture
def people():
    g = Graph(directed=True)
    alice = Node("1", {"name": "Alice", "city": "Belgrade", "years": 30})
    bob = Node("2", {"name": "Bob", "city": "Novi Sad", "years": 25})
    carol = Node("3", {"name": "Carol", "city": "Belgrade", "joined": date(2024, 3, 15)})
    for node in (alice, bob, carol):
        g.add_node(node)
    g.add_edge(Edge("e1", alice, bob, {"kind": "friend"}))
    g.add_edge(Edge("e2", alice, carol))
    return g


def test_search_does_not_look_into_edge_attributes(people):
    # only node attributes (names and values) are searched
    assert ids(SearchQuery("friend").apply(people)) == []


def test_search_matches_name_of_one_attribute_and_value_of_another(people):
    # "years" is an attribute NAME of nodes 1 and 2, "30" is a VALUE of node 1
    assert ids(SearchQuery("years").apply(people)) == ["1", "2"]
    assert ids(SearchQuery("30").apply(people)) == ["1"]


def test_search_with_no_match_keeps_directedness(people):
    result = SearchQuery("zzz").apply(people)
    assert result.nodes() == []
    assert result.is_directed() is True


# ============================================ filter: comparator x type matrix

# three nodes per type: "1" < "2" < "3"; the query value is always the one of node "2"
@pytest.fixture
def typed():
    g = Graph()
    values = {
        "i": (1, 5, 9),
        "f": (1.5, 2.5, 3.5),
        "s": ("apple", "banana", "cherry"),
        "d": (date(2023, 1, 1), date(2024, 3, 15), date(2025, 6, 30)),
    }
    for index, node_id in enumerate(("1", "2", "3")):
        g.add_node(Node(node_id, {name: triple[index] for name, triple in values.items()}))
    return g


_EXPECTED = {
    "==": ["2"],
    "!=": ["1", "3"],
    ">": ["3"],
    ">=": ["2", "3"],
    "<": ["1"],
    "<=": ["1", "2"],
}


@pytest.mark.parametrize("symbol", sorted(_EXPECTED))
@pytest.mark.parametrize(
    "attribute, raw",
    [("i", "5"), ("f", "2.5"), ("s", "banana"), ("d", "2024-03-15")],
    ids=["int", "float", "str", "date"],
)
def test_every_comparator_on_every_type(typed, attribute, raw, symbol):
    assert ids(run(f"{attribute} {symbol} {raw}", typed)) == _EXPECTED[symbol]


def test_matrix_covers_every_comparator():
    assert set(_EXPECTED) == {c.symbol for c in Comparator}


def test_attribute_name_is_case_sensitive(typed):
    assert ids(run("i == 5", typed)) == ["2"]
    assert run("I == 5", typed).nodes() == []


def test_int_attribute_accepts_float_text_only_if_it_is_an_integer(typed):
    # "5.0" is not a valid int -> every node fails to convert -> error, not a silent empty graph
    with pytest.raises(FilterTypeError):
        run("i == 5.0", typed)


# ================================================================ filter errors

@pytest.mark.parametrize(
    "attribute, bad_value",
    [
        ("i", "abc"),
        ("i", "3.5"),
        ("f", "abc"),
        ("d", "15.03.2024"),
        ("d", "2024-13-45"),
        ("d", "30"),
    ],
)
def test_wrong_value_type_raises_filter_type_error(typed, attribute, bad_value):
    with pytest.raises(FilterTypeError) as error:
        run(f"{attribute} > {bad_value}", typed)
    assert attribute in str(error.value)


@pytest.mark.parametrize("symbol", sorted(_EXPECTED))
def test_wrong_value_type_raises_for_every_comparator(typed, symbol):
    with pytest.raises(FilterTypeError):
        run(f"i {symbol} abc", typed)


def test_a_string_attribute_never_raises_a_type_error(typed):
    # any text is a valid str, so there is nothing to convert wrongly
    assert ids(run("s == 5", typed)) == []
    assert ids(run("s == 2024-03-15", typed)) == []


@pytest.mark.parametrize(
    "expression",
    ["", "   ", "i", "i 5", "i = 5", "i => 5", "i <> 5", "> 5", "i >", "i =="],
)
def test_bad_syntax_raises_invalid_query_error_before_the_graph_is_touched(typed, expression):
    with pytest.raises(InvalidQueryError) as error:
        run(expression, typed)
    assert error.type is InvalidQueryError  # syntax error, not a type error
    assert len(typed.nodes()) == 3


def test_failed_filter_leaves_the_graph_unchanged(typed):
    with pytest.raises(FilterTypeError):
        run("i > abc", typed)
    assert ids(typed) == ["1", "2", "3"]


def test_filter_type_error_message_is_user_readable(typed):
    with pytest.raises(FilterTypeError) as error:
        run("d > yesterday", typed)
    message = str(error.value)
    assert "yesterday" in message
    assert "date" in message
    assert "'d'" in message


# ================================================ successive operations / reset

@pytest.fixture
def workspace():
    g = Graph(directed=True)
    people = [
        ("1", "Alice", "Belgrade", 30),
        ("2", "Bob", "Novi Sad", 25),
        ("3", "Carol", "Belgrade", 40),
        ("4", "Dave", "Belgrade", 20),
        ("5", "Eve", "Nis", 35),
    ]
    nodes = {}
    for node_id, name, city, years in people:
        nodes[node_id] = Node(node_id, {"name": name, "city": city, "years": years})
        g.add_node(nodes[node_id])
    for edge_id, a, b in [("e1", "1", "2"), ("e2", "1", "3"), ("e3", "3", "4"), ("e4", "3", "5")]:
        g.add_edge(Edge(edge_id, nodes[a], nodes[b]))
    return Workspace("w", "stub", {}, g)


def test_filter_search_filter_search_chain(workspace):
    g2 = workspace.apply(FilterQuery.parse("years >= 25"))   # 1, 2, 3, 5
    g3 = workspace.apply(SearchQuery("belgrade"))            # 1, 3
    g4 = workspace.apply(FilterQuery.parse("years > 30"))    # 3
    g5 = workspace.apply(SearchQuery("carol"))               # 3
    assert [ids(g) for g in (g2, g3, g4, g5)] == [
        ["1", "2", "3", "5"], ["1", "3"], ["3"], ["3"],
    ]
    assert edge_ids(g3) == ["e2"]
    assert edge_ids(g4) == []
    assert len(workspace.queries) == 4


def test_search_then_search_narrows_the_result(workspace):
    workspace.apply(SearchQuery("belgrade"))  # 1, 3, 4
    workspace.apply(SearchQuery("a"))         # "name" contains "a" -> still 1, 3, 4
    assert ids(workspace.current_graph()) == ["1", "3", "4"]
    workspace.apply(SearchQuery("dav"))
    assert ids(workspace.current_graph()) == ["4"]


def test_undo_restores_every_intermediate_graph_in_reverse_order(workspace):
    g1 = workspace.current_graph()
    g2 = workspace.apply(SearchQuery("belgrade"))
    g3 = workspace.apply(FilterQuery.parse("years >= 30"))
    g4 = workspace.apply(SearchQuery("carol"))
    assert workspace.undo() is g3
    assert workspace.undo() is g2
    assert workspace.undo() is g1
    assert g4 is not g3


def test_failed_query_does_not_add_an_undo_step(workspace):
    g2 = workspace.apply(SearchQuery("belgrade"))
    with pytest.raises(FilterTypeError):
        workspace.apply(FilterQuery.parse("years > abc"))
    with pytest.raises(InvalidQueryError):
        workspace.apply(FilterQuery.parse("years"))
    # one undo goes back to the source, not "to before the failed query"
    assert workspace.undo() is workspace.source_graph
    assert g2 is not workspace.source_graph


def test_empty_intermediate_result_can_be_undone(workspace):
    workspace.apply(SearchQuery("belgrade"))
    workspace.apply(SearchQuery("nobody"))
    assert workspace.current_graph().nodes() == []
    workspace.undo()
    assert ids(workspace.current_graph()) == ["1", "3", "4"]


def test_reset_in_the_middle_of_a_chain_then_a_new_chain(workspace):
    workspace.apply(SearchQuery("belgrade"))
    workspace.apply(FilterQuery.parse("years > 30"))
    assert workspace.reset() is workspace.source_graph
    workspace.apply(FilterQuery.parse("years < 30"))  # 2, 4
    workspace.apply(SearchQuery("dave"))
    assert ids(workspace.current_graph()) == ["4"]
    assert len(workspace.queries) == 2


def test_reset_after_an_error_returns_the_source_graph(workspace):
    workspace.apply(SearchQuery("belgrade"))
    with pytest.raises(FilterTypeError):
        workspace.apply(FilterQuery.parse("years > abc"))
    assert workspace.reset() is workspace.source_graph
    assert workspace.queries == ()


def test_order_of_search_and_filter_does_not_change_the_node_set(workspace):
    # both operations are per-node predicates, so they commute
    source = workspace.source_graph
    a = FilterQuery.parse("years >= 30").apply(SearchQuery("belgrade").apply(source))
    b = SearchQuery("belgrade").apply(FilterQuery.parse("years >= 30").apply(source))
    assert ids(a) == ids(b) == ["1", "3"]
    assert edge_ids(a) == edge_ids(b) == ["e2"]


# ================================================= directed vs undirected graphs

def build_pair_graph(directed):
    # 1 -> 2, 2 -> 1 (antiparallel), 1 -> 2 again (parallel), 3 isolated from the search below
    g = Graph(directed=directed)
    a = Node("1", {"name": "A", "tag": "x", "n": 1})
    b = Node("2", {"name": "B", "tag": "x", "n": 2})
    c = Node("3", {"name": "C", "tag": "y", "n": 3})
    for node in (a, b, c):
        g.add_node(node)
    g.add_edge(Edge("ab", a, b))
    g.add_edge(Edge("ba", b, a))
    g.add_edge(Edge("ab2", a, b))
    g.add_edge(Edge("bc", b, c))
    return g


@pytest.mark.parametrize("directed", [True, False])
def test_search_and_filter_keep_all_edges_between_remaining_nodes(directed):
    g = build_pair_graph(directed)
    for result in (SearchQuery("x").apply(g), run("n <= 2", g)):
        assert ids(result) == ["1", "2"]
        assert edge_ids(result) == ["ab", "ab2", "ba"]  # antiparallel and parallel edges survive
        assert result.is_directed() is directed


@pytest.mark.parametrize("directed", [True, False])
def test_edge_orientation_is_not_changed_by_the_subgraph(directed):
    result = run("n <= 2", build_pair_graph(directed))
    assert (result.get_edge("ab").source.id, result.get_edge("ab").target.id) == ("1", "2")
    assert (result.get_edge("ba").source.id, result.get_edge("ba").target.id) == ("2", "1")


def test_directed_result_follows_edge_direction():
    result = run("n >= 2", build_pair_graph(directed=True))  # 2 -> 3 only
    assert [n.id for n in result.neighbors("2")] == ["3"]
    assert result.neighbors("3") == []


def test_undirected_result_ignores_edge_direction():
    result = run("n >= 2", build_pair_graph(directed=False))
    assert [n.id for n in result.neighbors("2")] == ["3"]
    assert [n.id for n in result.neighbors("3")] == ["2"]


@pytest.mark.parametrize("directed", [True, False])
def test_empty_result_keeps_directedness(directed):
    g = build_pair_graph(directed)
    assert run("n > 100", g).is_directed() is directed
    assert SearchQuery("zzz").apply(g).is_directed() is directed


@pytest.mark.parametrize("directed", [True, False])
def test_successive_operations_keep_directedness(directed):
    ws = Workspace("w", "stub", {}, build_pair_graph(directed))
    ws.apply(SearchQuery("x"))
    ws.apply(FilterQuery.parse("n >= 1"))
    assert ws.current_graph().is_directed() is directed
    assert ws.source_graph.is_directed() is directed


# ============================================================== cyclic graphs

def build_cycle(directed):
    # 1 -> 2 -> 3 -> 1 (triangle) plus a tail 3 -> 4
    g = Graph(directed=directed)
    nodes = [Node(str(i), {"name": f"N{i}", "n": i}) for i in (1, 2, 3, 4)]
    for node in nodes:
        g.add_node(node)
    n1, n2, n3, n4 = nodes
    g.add_edge(Edge("e12", n1, n2))
    g.add_edge(Edge("e23", n2, n3))
    g.add_edge(Edge("e31", n3, n1))
    g.add_edge(Edge("e34", n3, n4))
    return g


@pytest.mark.parametrize("directed", [True, False])
def test_the_test_graph_is_cyclic(directed):
    assert build_cycle(directed).has_cycle()


@pytest.mark.parametrize("directed", [True, False])
def test_cycle_survives_when_all_its_nodes_match(directed):
    result = run("n <= 3", build_cycle(directed))  # drops the tail 4
    assert ids(result) == ["1", "2", "3"]
    assert edge_ids(result) == ["e12", "e23", "e31"]
    assert result.has_cycle()


@pytest.mark.parametrize("directed", [True, False])
def test_cycle_is_broken_when_one_of_its_nodes_is_removed(directed):
    result = run("n != 2", build_cycle(directed))
    assert ids(result) == ["1", "3", "4"]
    assert edge_ids(result) == ["e31", "e34"]
    assert not result.has_cycle()


@pytest.mark.parametrize("directed", [True, False])
def test_search_on_a_cyclic_graph_finishes_and_returns_a_subgraph(directed):
    result = SearchQuery("n").apply(build_cycle(directed))  # every node matches
    assert ids(result) == ["1", "2", "3", "4"]
    assert edge_ids(result) == ["e12", "e23", "e31", "e34"]
    assert result.has_cycle()


def test_self_loop_is_kept_with_its_node_and_dropped_with_it():
    g = Graph(directed=True)
    a, b = Node("1", {"n": 1}), Node("2", {"n": 2})
    g.add_node(a)
    g.add_node(b)
    g.add_edge(Edge("loop", a, a))
    g.add_edge(Edge("ab", a, b))
    kept = run("n == 1", g)
    assert edge_ids(kept) == ["loop"]
    assert kept.has_cycle()
    dropped = run("n == 2", g)
    assert dropped.edges() == []
    assert not dropped.has_cycle()


def test_two_node_cycle_in_a_directed_graph():
    g = Graph(directed=True)
    a, b = Node("1", {"n": 1}), Node("2", {"n": 2})
    g.add_node(a)
    g.add_node(b)
    g.add_edge(Edge("ab", a, b))
    g.add_edge(Edge("ba", b, a))
    result = run("n >= 1", g)
    assert edge_ids(result) == ["ab", "ba"]
    assert result.has_cycle()
    assert not run("n == 1", g).has_cycle()


@pytest.mark.parametrize("directed", [True, False])
def test_successive_operations_on_a_cyclic_graph(directed):
    ws = Workspace("w", "stub", {}, build_cycle(directed))
    ws.apply(SearchQuery("n"))                 # 1, 2, 3, 4
    ws.apply(FilterQuery.parse("n <= 3"))      # 1, 2, 3: cycle kept
    assert ws.current_graph().has_cycle()
    ws.apply(FilterQuery.parse("n >= 2"))      # 2, 3: cycle broken
    assert ids(ws.current_graph()) == ["2", "3"]
    assert not ws.current_graph().has_cycle()
    ws.undo()
    assert ws.current_graph().has_cycle()      # the cycle is back after undo
    ws.reset()
    assert ws.current_graph() is ws.source_graph
    assert ws.source_graph.has_cycle()


def test_filter_can_split_a_connected_cyclic_graph_into_parts():
    g = build_cycle(directed=False)
    assert g.is_connected()
    result = run("n != 3", g)  # 1 - 2 stay connected, 4 loses its only neighbour
    assert ids(result) == ["1", "2", "4"]
    assert not result.is_connected()