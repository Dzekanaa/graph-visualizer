"""Exceptions raised by the api package.

Plugin related exceptions (PluginError, InvalidParameterError,
DataSourceError) are added here in the "Plugin API" issue.
"""


class GraphError(Exception):
    """Base class for all graph model errors."""


class DuplicateIdError(GraphError):
    """A node or an edge with the same id already exists in the graph."""


class NodeNotFoundError(GraphError):
    """The requested node does not exist in the graph."""


class EdgeNotFoundError(GraphError):
    """The requested edge does not exist in the graph."""
