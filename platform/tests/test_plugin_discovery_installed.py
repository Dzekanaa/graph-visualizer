from importlib.metadata import entry_points

import pytest

from core.plugins import PluginLoader, PluginRegistry


def _installed(group: str, name: str) -> bool:
    return any(ep.name == name for ep in entry_points(group=group))


pytestmark = pytest.mark.skipif(
    not (
        _installed(PluginLoader.DATA_SOURCE_GROUP, "stub-data-source")
        and _installed(PluginLoader.VISUALIZER_GROUP, "stub-visualizer")
    ),
    reason="stub plugins are not installed in this environment",
)


def test_registry_finds_installed_stub_plugins():
    registry = PluginRegistry()

    registry.load_from(PluginLoader())

    assert registry.get_data_source("stub-data-source").name() == "Stub Data Source"
    assert registry.get_visualizer("stub-visualizer").name() == "Stub Visualizer"
