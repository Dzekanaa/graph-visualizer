"""Description of a plugin input parameter."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PluginParameter:
    """Describes one input parameter of a data source plugin.

    The platform uses it to build the input form and to validate values.

    Attributes:
        name: Parameter key used in the `params` dict passed to `load`.
        description: Human readable text shown to the user.
        value_type: Expected Python type of the value (e.g. str, int).
        required: Whether the parameter must be provided.
        default: Value used for an optional parameter that is not provided.
    """

    name: str
    description: str
    value_type: type
    required: bool = True
    default: Any = None
