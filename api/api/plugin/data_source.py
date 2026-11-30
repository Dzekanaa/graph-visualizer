"""Data source plugin abstraction."""

from __future__ import annotations

from abc import abstractmethod
from typing import Any

from api.exceptions import InvalidParameterError
from api.model.graph import Graph
from api.plugin.parameter import PluginParameter
from api.plugin.plugin import Plugin


class DataSourcePlugin(Plugin):
    """A plugin that reads some data source and produces a `Graph`."""

    @abstractmethod
    def parameters(self) -> list[PluginParameter]:
        """Return the input parameters this plugin needs (may be empty)."""

    @abstractmethod
    def load(self, params: dict[str, Any]) -> Graph:
        """Load the data source and build a graph.

        Args:
            params: Parameter values keyed by `PluginParameter.name`.

        Returns:
            The loaded graph.

        Raises:
            InvalidParameterError: If the parameters are invalid.
            DataSourceError: If the data cannot be read or parsed.
        """

    def validate_params(self, params: dict[str, Any]) -> None:
        """Check `params` against `parameters()`.

        Implementations of `load` can call this first. Values must already
        have the declared `value_type` (use `ValueConverter.convert_to` to
        convert raw strings).

        Raises:
            InvalidParameterError: On an unknown parameter, a missing required
                parameter or a value of the wrong type.
        """
        declared = {p.name: p for p in self.parameters()}

        unknown = sorted(set(params) - set(declared))
        if unknown:
            raise InvalidParameterError(f"Unknown parameter(s): {', '.join(unknown)}")

        for parameter in declared.values():
            value = params.get(parameter.name)
            if value is None:
                if parameter.required:
                    raise InvalidParameterError(
                        f"Missing required parameter '{parameter.name}'"
                    )
                continue
            if not isinstance(value, parameter.value_type):
                raise InvalidParameterError(
                    f"Parameter '{parameter.name}' must be "
                    f"{parameter.value_type.__name__}, got {type(value).__name__}"
                )
