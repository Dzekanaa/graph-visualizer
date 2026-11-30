# Platform exceptions (Core).

class InvalidQueryError(Exception):
    # Invalid query (empty, wrong syntax, unknown comparator...)
    pass


class FilterTypeError(InvalidQueryError):
    # Filter value cannot be converted to the type of the attribute (e.g. 'abc' for an int attribute)
    pass