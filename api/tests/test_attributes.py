"""Attribute types are preserved (int, str, float, date)."""

from datetime import date

import pytest

from api.model import Edge, Graph, Node

TYPED_VALUES = [
    ("count", 42, int),
    ("name", "Ana", str),
    ("score", 3.5, float),
    ("born", date(1999, 5, 17), date),
]


@pytest.mark.parametrize("name,value,expected_type", TYPED_VALUES)
def test_node_attribute_keeps_its_type(name, value, expected_type):
    node = Node("n")
    node.set_attribute(name, value)
    result = node.get_attribute(name)
    assert result == value
    assert type(result) is expected_type


@pytest.mark.parametrize("name,value,expected_type", TYPED_VALUES)
def test_node_constructor_keeps_attribute_types(name, value, expected_type):
    node = Node("n", {name: value})
    assert type(node.attributes[name]) is expected_type


@pytest.mark.parametrize("name,value,expected_type", TYPED_VALUES)
def test_edge_attribute_keeps_its_type(name, value, expected_type):
    a, b = Node("a"), Node("b")
    edge = Edge("e", a, b, {name: value})
    assert edge.attributes[name] == value
    assert type(edge.attributes[name]) is expected_type


def test_all_four_types_on_one_node():
    node = Node("n", {"i": 1, "s": "1", "f": 1.0, "d": date(2026, 11, 30)})
    assert type(node.get_attribute("i")) is int
    assert type(node.get_attribute("s")) is str
    assert type(node.get_attribute("f")) is float
    assert type(node.get_attribute("d")) is date


def test_date_is_not_stored_as_string():
    node = Node("n", {"d": date(2026, 11, 30)})
    assert not isinstance(node.get_attribute("d"), str)


def test_int_and_equal_str_are_different_values():
    assert Node("a", {"v": 1}).get_attribute("v") != Node(
        "b", {"v": "1"}
    ).get_attribute("v")


def test_attribute_types_survive_subgraph():
    g = Graph()
    node = Node("n", {"i": 1, "d": date(2026, 1, 1)})
    g.add_node(node)
    sub = g.subgraph([node])
    assert type(sub.get_node("n").get_attribute("i")) is int
    assert type(sub.get_node("n").get_attribute("d")) is date


def test_set_attribute_overwrites_existing_value():
    node = Node("n", {"v": 1})
    node.set_attribute("v", "one")
    assert node.get_attribute("v") == "one"


def test_has_attribute():
    node = Node("n", {"v": 1})
    assert node.has_attribute("v") is True
    assert node.has_attribute("missing") is False


def test_get_missing_attribute_raises_key_error():
    with pytest.raises(KeyError):
        Node("n").get_attribute("missing")


@pytest.mark.parametrize("bad_value", [None, [1, 2], {"a": 1}, (1, 2), True, b"x"])
def test_unsupported_attribute_value_raises_type_error(bad_value):
    node = Node("n")
    with pytest.raises(TypeError):
        node.set_attribute("v", bad_value)
    assert node.has_attribute("v") is False


def test_unsupported_value_in_constructor_raises_type_error():
    with pytest.raises(TypeError):
        Node("n", {"v": [1]})
    with pytest.raises(TypeError):
        Edge("e", Node("a"), Node("b"), {"v": None})


def test_non_string_attribute_name_raises_type_error():
    with pytest.raises(TypeError):
        Node("n").set_attribute(1, "x")
