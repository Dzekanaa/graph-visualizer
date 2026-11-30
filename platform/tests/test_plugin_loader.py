import logging
from importlib.metadata import EntryPoint

from core.plugins import PluginLoader
from stub_data_source.plugins import StubDataSourcePlugin
from stub_data_source.plugins import StubVisualizerPlugin


class FakeEntryPoint:

    def __init__(self, name, factory=None, error=None):
        self.name = name
        self._factory = factory
        self._error = error

    def load(self):
        if self._error is not None:
            raise self._error
        return self._factory


def provider_for(**groups):
    mapping = {
        PluginLoader.DATA_SOURCE_GROUP: groups.get("data_source", []),
        PluginLoader.VISUALIZER_GROUP: groups.get("visualizer", []),
    }
    return lambda group: mapping.get(group, [])


def test_group_names_are_the_documented_ones():
    assert PluginLoader.DATA_SOURCE_GROUP == "graph.data_source"
    assert PluginLoader.VISUALIZER_GROUP == "graph.visualizer"


def test_asks_provider_for_the_right_groups():
    asked = []

    def provider(group):
        asked.append(group)
        return []

    loader = PluginLoader(provider)
    loader.load_data_sources()
    loader.load_visualizers()

    assert asked == ["graph.data_source", "graph.visualizer"]


def test_instantiates_plugins_from_entry_points():
    loader = PluginLoader(
        provider_for(
            data_source=[FakeEntryPoint("ds", StubDataSourcePlugin)],
            visualizer=[FakeEntryPoint("vis", StubVisualizerPlugin)],
        )
    )

    (data_source,) = loader.load_data_sources()
    (visualizer,) = loader.load_visualizers()

    assert isinstance(data_source, StubDataSourcePlugin)
    assert isinstance(visualizer, StubVisualizerPlugin)


def test_every_load_creates_new_instances():
    loader = PluginLoader(
        provider_for(data_source=[FakeEntryPoint("ds", StubDataSourcePlugin)])
    )

    assert loader.load_data_sources()[0] is not loader.load_data_sources()[0]


def test_no_plugins_gives_empty_lists():
    loader = PluginLoader(provider_for())

    assert loader.load_data_sources() == []
    assert loader.load_visualizers() == []


def test_plugin_that_fails_to_import_is_skipped_and_logged(caplog):
    loader = PluginLoader(
        provider_for(
            data_source=[
                FakeEntryPoint("broken", error=ImportError("no module named x")),
                FakeEntryPoint("good", StubDataSourcePlugin),
            ]
        )
    )

    with caplog.at_level(logging.ERROR, logger="core.plugins.loader"):
        plugins = loader.load_data_sources()

    assert [type(p) for p in plugins] == [StubDataSourcePlugin]
    assert "broken" in caplog.text
    assert "failed to load" in caplog.text


def test_plugin_whose_constructor_raises_is_skipped(caplog):
    def exploding_factory():
        raise RuntimeError("boom")

    loader = PluginLoader(
        provider_for(
            visualizer=[
                FakeEntryPoint("exploding", exploding_factory),
                FakeEntryPoint("good", StubVisualizerPlugin),
            ]
        )
    )

    with caplog.at_level(logging.ERROR, logger="core.plugins.loader"):
        plugins = loader.load_visualizers()

    assert [type(p) for p in plugins] == [StubVisualizerPlugin]
    assert "exploding" in caplog.text


def test_object_of_the_wrong_type_is_skipped(caplog):
    loader = PluginLoader(
        provider_for(
            data_source=[
                FakeEntryPoint("not-a-plugin", dict),
                FakeEntryPoint("wrong-kind", StubVisualizerPlugin),
            ]
        )
    )

    with caplog.at_level(logging.ERROR, logger="core.plugins.loader"):
        plugins = loader.load_data_sources()

    assert plugins == []
    assert "not-a-plugin" in caplog.text
    assert "wrong-kind" in caplog.text


def test_real_entry_point_with_missing_module_is_skipped(caplog):
    entry_point = EntryPoint(
        name="ghost",
        value="module_that_does_not_exist:Plugin",
        group=PluginLoader.DATA_SOURCE_GROUP,
    )
    loader = PluginLoader(lambda group: [entry_point])

    with caplog.at_level(logging.ERROR, logger="core.plugins.loader"):
        assert loader.load_data_sources() == []

    assert "ghost" in caplog.text


def test_real_entry_point_loads_a_plugin_class():
    entry_point = EntryPoint(
        name="stub-data-source",
        value="stub_data_source.plugin:StubDataSourcePlugin",
        group=PluginLoader.DATA_SOURCE_GROUP,
    )
    loader = PluginLoader(lambda group: [entry_point])

    (plugin,) = loader.load_data_sources()

    assert isinstance(plugin, StubDataSourcePlugin)
