import logging

import pytest

from api.exceptions import PluginError
from core.plugins import (
    DuplicatePluginError,
    PluginLoader,
    PluginNotFoundError,
    PluginRegistry,
)
from stub_data_source.plugins import StubDataSourcePlugin
from stub_data_source.plugins import StubVisualizerPlugin


class _FixedLoader(PluginLoader):

    def __init__(self, data_sources=(), visualizers=()):
        super().__init__()
        self._data_sources = list(data_sources)
        self._visualizers = list(visualizers)

    def load_data_sources(self):
        return self._data_sources

    def load_visualizers(self):
        return self._visualizers


class _BrokenIdentifierDataSource(StubDataSourcePlugin):
    def identifier(self) -> str:
        raise RuntimeError("identifier is broken")


@pytest.fixture
def registry() -> PluginRegistry:
    return PluginRegistry()


def test_empty_registry_lists_nothing(registry):
    assert registry.data_sources() == []
    assert registry.visualizers() == []


def test_register_and_list_in_registration_order(registry):
    first, second = StubDataSourcePlugin(), _OtherDataSource()
    registry.register_data_source(first)
    registry.register_data_source(second)

    assert registry.data_sources() == [first, second]


def test_get_returns_the_registered_instance(registry):
    data_source, visualizer = StubDataSourcePlugin(), StubVisualizerPlugin()
    registry.register_data_source(data_source)
    registry.register_visualizer(visualizer)

    assert registry.get_data_source("stub-data-source") is data_source
    assert registry.get_visualizer("stub-visualizer") is visualizer


def test_listing_returns_a_copy(registry):
    registry.register_data_source(StubDataSourcePlugin())

    registry.data_sources().clear()

    assert len(registry.data_sources()) == 1


def test_unknown_data_source_raises_with_available_ids(registry):
    registry.register_data_source(StubDataSourcePlugin())

    with pytest.raises(PluginNotFoundError) as error:
        registry.get_data_source("missing")

    assert "missing" in str(error.value)
    assert "stub-data-source" in str(error.value)


def test_unknown_visualizer_raises(registry):
    with pytest.raises(PluginNotFoundError):
        registry.get_visualizer("missing")


def test_registry_errors_are_plugin_errors():
    assert issubclass(PluginNotFoundError, PluginError)
    assert issubclass(DuplicatePluginError, PluginError)


def test_duplicate_identifier_is_rejected(registry):
    original = StubDataSourcePlugin()
    registry.register_data_source(original)

    with pytest.raises(DuplicatePluginError):
        registry.register_data_source(StubDataSourcePlugin())

    assert registry.data_sources() == [original]


def test_data_sources_and_visualizers_have_separate_namespaces(registry):
    class SameId(StubVisualizerPlugin):
        def identifier(self) -> str:
            return "stub-data-source"

    registry.register_data_source(StubDataSourcePlugin())
    registry.register_visualizer(SameId())  # must not clash

    assert len(registry.data_sources()) == 1
    assert len(registry.visualizers()) == 1


def test_register_rejects_wrong_plugin_kind(registry):
    with pytest.raises(TypeError):
        registry.register_data_source(StubVisualizerPlugin())
    with pytest.raises(TypeError):
        registry.register_visualizer(StubDataSourcePlugin())


def test_load_from_registers_everything_the_loader_found(registry):
    data_source, visualizer = StubDataSourcePlugin(), StubVisualizerPlugin()

    registry.load_from(_FixedLoader([data_source], [visualizer]))

    assert registry.data_sources() == [data_source]
    assert registry.visualizers() == [visualizer]


def test_load_from_skips_duplicates_and_logs(registry, caplog):
    first, duplicate = StubDataSourcePlugin(), StubDataSourcePlugin()

    with caplog.at_level(logging.WARNING, logger="core.plugins.registry"):
        registry.load_from(_FixedLoader([first, duplicate]))

    assert registry.data_sources() == [first]
    assert "already registered" in caplog.text


def test_load_from_skips_plugin_that_cannot_be_registered(registry, caplog):
    good = StubDataSourcePlugin()

    with caplog.at_level(logging.ERROR, logger="core.plugins.registry"):
        registry.load_from(_FixedLoader([_BrokenIdentifierDataSource(), good]))

    assert registry.data_sources() == [good]
    assert "could not register" in caplog.text


class _OtherDataSource(StubDataSourcePlugin):
    def identifier(self) -> str:
        return "other-data-source"
