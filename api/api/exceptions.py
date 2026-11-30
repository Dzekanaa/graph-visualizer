"""Exceptions raised by the api package."""


class GraphError(Exception):
    """Base class for all graph model errors."""


class DuplicateIdError(GraphError):
    """A node or an edge with the same id already exists in the graph."""


class NodeNotFoundError(GraphError):
    """The requested node does not exist in the graph."""


class EdgeNotFoundError(GraphError):
    """The requested edge does not exist in the graph."""


class PluginError(Exception):
    """Base class for all plugin related errors."""


class InvalidParameterError(PluginError):
    """Plugin input parameters are missing, unknown or of the wrong type."""


class DataSourceError(PluginError):
    """A data source plugin failed to load or parse its data."""
