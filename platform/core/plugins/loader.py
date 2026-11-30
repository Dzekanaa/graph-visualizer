from __future__ import annotations

import logging
from importlib.metadata import EntryPoint, entry_points
from typing import Callable, Iterable, TypeVar

from api.plugin import DataSourcePlugin, Plugin, VisualizerPlugin

logger = logging.getLogger(__name__)

EntryPointsProvider = Callable[[str], Iterable[EntryPoint]]

P = TypeVar("P", bound=Plugin)


def installed_entry_points(group: str) -> Iterable[EntryPoint]:
    return entry_points(group=group)


class PluginLoader:
    DATA_SOURCE_GROUP = "graph.data_source"
    VISUALIZER_GROUP = "graph.visualizer"

    def __init__(self, entry_points_provider: EntryPointsProvider | None = None) -> None:
        self._entry_points_provider = entry_points_provider or installed_entry_points

    def load_data_sources(self) -> list[DataSourcePlugin]:
        return self._load_group(self.DATA_SOURCE_GROUP, DataSourcePlugin)

    def load_visualizers(self) -> list[VisualizerPlugin]:
        return self._load_group(self.VISUALIZER_GROUP, VisualizerPlugin)

    def _load_group(self, group: str, expected_type: type[P]) -> list[P]:
        plugins: list[P] = []
        for entry_point in self._entry_points_provider(group):
            plugin = self._instantiate(entry_point, group, expected_type)
            if plugin is not None:
                plugins.append(plugin)
        return plugins

    @staticmethod
    def _instantiate(entry_point: EntryPoint, group: str, expected_type: type[P]) -> P | None:
        try:
            factory = entry_point.load()
            plugin = factory()
        except Exception:
            logger.exception(
                "Skipping plugin '%s' (group '%s'): failed to load",
                entry_point.name,
                group,
            )
            return None

        if not isinstance(plugin, expected_type):
            logger.error(
                "Skipping plugin '%s' (group '%s'): expected a %s, got %s",
                entry_point.name,
                group,
                expected_type.__name__,
                type(plugin).__name__,
            )
            return None
        return plugin
