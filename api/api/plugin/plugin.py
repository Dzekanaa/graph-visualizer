"""Base class of all plugins."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Plugin(ABC):
    """Common base of data source and visualizer plugins."""

    @abstractmethod
    def identifier(self) -> str:
        """Return a unique, stable id of the plugin (e.g. "json-data-source")."""

    @abstractmethod
    def name(self) -> str:
        """Return the human readable name shown in the user interface."""
