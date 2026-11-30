from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from api.plugin import ValueConverter

from core.comparator import Comparator
from core.exceptions import FilterTypeError, InvalidQueryError
from core.graph_query import GraphQuery

if TYPE_CHECKING:
    from api.model import AttributeValue, Graph

_EXPECTED_FORMAT = "Expected format: <attribute> <comparator> <value>, e.g. 'Age >= 30'."

# <attribute> <comparator> <value>; spaces around the comparator are optional ('Age>=30' is valid).
# The comparator is the first run of the characters = ! < > so unknown ones ('=', '=>', '<>')
# can be reported as 'unknown comparator' and not as a syntax error.
_EXPRESSION_RE = re.compile(
    r"(?P<attribute>[^=!<>]*?)\s*(?P<comparator>[=!<>]+)\s*(?P<value>.*)"
)


@dataclass(frozen=True)
class FilterQuery(GraphQuery):
    # Filter by a single condition: <attribute> <comparator> <value>
    #
    # Syntax rules:
    #  - attribute names may contain spaces, but not the characters = ! < >
    #  - the value is kept as raw text; it is converted to the type of the attribute later
    #    (convert_value_for), because the type is known only from the nodes of the graph
    #  - a value in quotes ("John Doe" or 'John Doe') is taken without the quotes
    #  - the value must not be missing (use "" for an empty string)

    attribute: str
    comparator: Comparator
    raw_value: str

    @staticmethod
    def parse(expression: str) -> FilterQuery:
        # Raises InvalidQueryError for an empty expression, invalid syntax or an unknown comparator
        if not isinstance(expression, str) or not expression.strip():
            raise InvalidQueryError(f"Filter expression must not be empty. {_EXPECTED_FORMAT}")

        match = _EXPRESSION_RE.fullmatch(expression.strip())
        if match is None:
            raise InvalidQueryError(
                f"Invalid filter syntax: '{expression.strip()}'. {_EXPECTED_FORMAT}"
            )

        comparator = Comparator.from_symbol(match["comparator"])

        attribute = match["attribute"].strip()
        if not attribute:
            raise InvalidQueryError(f"Attribute name is missing in the filter. {_EXPECTED_FORMAT}")

        value = match["value"].strip()
        if not value:
            raise InvalidQueryError(f"Value is missing in the filter. {_EXPECTED_FORMAT}")
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]

        return FilterQuery(attribute, comparator, value)

    def convert_value_for(self, current_value: AttributeValue) -> AttributeValue:
        # Converts raw_value to the type of the given attribute value (int, float, date or str)
        # Raises FilterTypeError if the value does not fit that type
        target = type(current_value)
        try:
            return ValueConverter.convert_to(self.raw_value, target)
        except ValueError:
            raise FilterTypeError(
                f"Value '{self.raw_value}' is not a valid {target.__name__} "
                f"for attribute '{self.attribute}'."
            ) from None

    def apply(self, graph: Graph) -> Graph:
        # TODO(feature-filter): the filtering of a graph is a separate issue; not part of the parser.
        raise NotImplementedError("FilterQuery.apply is implemented in the filter issue.")