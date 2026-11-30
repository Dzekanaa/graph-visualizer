from api.exceptions import PluginError


class PluginNotFoundError(PluginError):
    """No plugin with the requested identifier is registered."""


class DuplicatePluginError(PluginError):
    """A plugin of the same kind with the same identifier is already registered."""
