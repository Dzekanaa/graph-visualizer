from datetime import date

import pytest

from api.exceptions import InvalidParameterError
from api.model import Graph
from api.plugin import DataSourcePlugin
from stub_data_source.plugin import StubDataSourcePlugin


@pytest.fixture
def plugin() -> StubDataSourcePlugin:
    return StubDataSourcePlugin()


def test_is_a_data_source_plugin(plugin):
    assert isinstance(plugin, DataSourcePlugin)
    assert plugin.identifier() == "stub-data-source"
    assert plugin.name() == "Stub Data Source"


def test_load_returns_known_graph(plugin):
    graph = plugin.load({})

    assert isinstance(graph, Graph)
    assert graph.is_directed()
    assert [n.id for n in graph.nodes()] == ["n1", "n2", "n3"]
    assert [e.id for e in graph.edges()] == ["e1", "e2", "e3"]
    assert graph.is_connected()
    assert graph.has_cycle()


def test_graph_has_mixed_attribute_types(plugin):
    ana = plugin.load({}).get_node("n1")

    assert ana.get_attribute("name") == "Ana"
    assert isinstance(ana.get_attribute("name"), str)
    assert ana.get_attribute("age") == 30
    assert isinstance(ana.get_attribute("age"), int)
    assert ana.get_attribute("height") == 1.65
    assert isinstance(ana.get_attribute("height"), float)
    assert ana.get_attribute("birthday") == date(1994, 3, 12)
    assert isinstance(ana.get_attribute("birthday"), date)


def test_edges_connect_the_expected_nodes(plugin):
    graph = plugin.load({})

    ends = [(e.source.id, e.target.id) for e in graph.edges()]
    assert ends == [("n1", "n2"), ("n2", "n3"), ("n3", "n1")]
    assert graph.get_edge("e1").attributes["since"] == date(2015, 9, 1)
    assert graph.get_edge("e2").attributes["weight"] == 1.0


def test_every_load_returns_a_new_graph(plugin):
    first = plugin.load({})
    second = plugin.load({})

    assert first is not second
    first.remove_node("n1")
    assert len(second.nodes()) == 3


def test_declares_one_optional_parameter(plugin):
    (parameter,) = plugin.parameters()

    assert parameter.name == "name_prefix"
    assert parameter.value_type is str
    assert parameter.required is False


def test_optional_parameter_is_used(plugin):
    graph = plugin.load({"name_prefix": "Dr "})

    assert [n.get_attribute("name") for n in graph.nodes()] == [
        "Dr Ana",
        "Dr Pera",
        "Dr Jova",
    ]


def test_parameter_can_be_omitted(plugin):
    graph = plugin.load({})

    assert graph.get_node("n2").get_attribute("name") == "Pera"


def test_records_that_load_was_called(plugin):
    assert plugin.load_called is False
    assert plugin.load_count == 0
    assert plugin.received_params is None

    plugin.load({"name_prefix": "x"})
    plugin.load({})

    assert plugin.load_called is True
    assert plugin.load_count == 2
    assert plugin.load_calls == [{"name_prefix": "x"}, {}]
    assert plugin.received_params == {}


def test_recorded_params_are_a_copy(plugin):
    params = {"name_prefix": "x"}
    plugin.load(params)
    params["name_prefix"] = "changed"

    assert plugin.received_params == {"name_prefix": "x"}


def test_unknown_parameter_is_rejected_but_call_is_recorded(plugin):
    with pytest.raises(InvalidParameterError):
        plugin.load({"nope": 1})

    assert plugin.load_count == 1


def test_parameter_of_wrong_type_is_rejected(plugin):
    with pytest.raises(InvalidParameterError):
        plugin.load({"name_prefix": 5})
