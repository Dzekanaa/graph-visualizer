# Platform exceptions (Core).

class InvalidQueryError(Exception):
    # Invalid query (empty, wrong syntax, unknown comparator...)
    pass


class FilterTypeError(InvalidQueryError):
    # Filter value cannot be converted to the type of the attribute (e.g. 'abc' for an int attribute)
    pass


class WorkspaceNotFoundError(Exception):
    # The requested workspace does not exist (never created or already removed)
    pass