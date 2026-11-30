from __future__ import annotations

import operator
from enum import Enum
from typing import Any

from core.exceptions import InvalidQueryError


class Comparator(Enum):
    # Comparators supported by the filter: ==, !=, >, >=, <, <=
    # The value of every member is its symbol, so Comparator("==") is Comparator.EQ

    EQ = "=="
    NE = "!="
    GT = ">"
    GE = ">="
    LT = "<"
    LE = "<="

    @property
    def symbol(self) -> str:
        return self.value

    @classmethod
    def from_symbol(cls, symbol: str) -> Comparator:
        # Raises InvalidQueryError for an unknown comparator (e.g. '=', '=>', '<>')
        try:
            return cls(symbol)
        except ValueError:
            supported = ", ".join(member.symbol for member in cls)
            raise InvalidQueryError(
                f"Unknown comparator '{symbol}'. Supported comparators: {supported}."
            ) from None

    def compare(self, left: Any, right: Any) -> bool:
        # Applies the comparator: left <comparator> right
        # Both values are expected to be of the same type (the filter converts the value first)
        return _OPERATORS[self](left, right)


_OPERATORS = {
    Comparator.EQ: operator.eq,
    Comparator.NE: operator.ne,
    Comparator.GT: operator.gt,
    Comparator.GE: operator.ge,
    Comparator.LT: operator.lt,
    Comparator.LE: operator.le,
}
