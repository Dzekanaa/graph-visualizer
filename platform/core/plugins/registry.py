from __future__ import annotations

import logging
from typing import Callable, TypeVar

from api.plugin import DataSourcePlugin, Plugin, VisualizerPlugin

from core.plugins.exceptions import DuplicatePluginError, PluginNotFoundError
from core.plugins.loader import PluginLoader

logger = logging.getLogger(__name__)

P = TypeVar("P", bound=Plugin)


class PluginRegistry:
    def __init__(self) -> None:
        self._data_sources: dict[str, DataSourcePlugin] = {}
        self._visualizers: dict[str, VisualizerPlugin] = {}

    #registration
    def register_data_source(self, plugin: DataSourcePlugin) -> None:
        self._register(self._data_sources, plugin, DataSourcePlugin)

    def register_visualizer(self, plugin: VisualizerPlugin) -> None:
        self._register(self._visualizers, plugin, VisualizerPlugin)

    def load_from(self, loader: PluginLoader) -> None:
        for data_source in loader.load_data_sources():
            self._register_or_skip(self.register_data_source, data_source)
        for visualizer in loader.load_visualizers():
            self._register_or_skip(self.register_visualizer, visualizer)

    #lookup
    def data_sources(self) -> list[DataSourcePlugin]:
        return list(self._data_sources.values())

    def visualizers(self) -> list[VisualizerPlugin]:
        return list(self._visualizers.values())

    def get_data_source(self, identifier: str) -> DataSourcePlugin:
        return self._get(self._data_sources, identifier, "data source")

    def get_visualizer(self, identifier: str) -> VisualizerPlugin:
        return self._get(self._visualizers, identifier, "visualizer")

    #helpers
    @staticmethod
    def _register(store: dict[str, P], plugin: P, expected_type: type[P]) -> None:
        if not isinstance(plugin, expected_type):
            raise TypeError(
                f"Expected a {expected_type.__name__}, got {type(plugin).__name__}"
            )
        identifier = plugin.identifier()
        if identifier in store:
            raise DuplicatePluginError(
                f"A {expected_type.__name__} with identifier '{identifier}' "
                "is already registered"
            )
        store[identifier] = plugin

    @staticmethod
    def _register_or_skip(register: Callable[[P], None], plugin: P) -> None:
        try:
            register(plugin)
        except DuplicatePluginError as error:
            logger.warning("Skipping plugin: %s", error)
        except Exception:
            logger.exception("Skipping plugin %r: could not register it", plugin)

    @staticmethod
    def _get(store: dict[str, P], identifier: str, kind: str) -> P:
        try:
            return store[identifier]
        except KeyError:
            available = ", ".join(sorted(store)) or "none"
            raise PluginNotFoundError(
                f"No {kind} plugin '{identifier}' (available: {available})"
            ) from None
