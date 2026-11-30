from datetime import date

import pytest

from core.comparator import Comparator
from core.exceptions import FilterTypeError, InvalidQueryError
from core.filter_query import FilterQuery
from core.graph_query import GraphQuery


# ---------------------------------------------------------------- Comparator

@pytest.mark.parametrize(
    "symbol, expected",
    [
        ("==", Comparator.EQ),
        ("!=", Comparator.NE),
        (">", Comparator.GT),
        (">=", Comparator.GE),
        ("<", Comparator.LT),
        ("<=", Comparator.LE),
    ],
)
def test_comparator_from_symbol(symbol, expected):
    assert Comparator.from_symbol(symbol) is expected
    assert expected.symbol == symbol


@pytest.mark.parametrize("symbol", ["=", "=>", "=<", "<>", "===", "!", "", "eq"])
def test_comparator_from_unknown_symbol_raises(symbol):
    with pytest.raises(InvalidQueryError, match="Unknown comparator"):
        Comparator.from_symbol(symbol)


@pytest.mark.parametrize(
    "comparator, left, right, expected",
    [
        (Comparator.EQ, 5, 5, True),
        (Comparator.EQ, 5, 6, False),
        (Comparator.NE, 5, 6, True),
        (Comparator.NE, 5, 5, False),
        (Comparator.GT, 6, 5, True),
        (Comparator.GT, 5, 5, False),
        (Comparator.GE, 5, 5, True),
        (Comparator.GE, 4, 5, False),
        (Comparator.LT, 4, 5, True),
        (Comparator.LT, 5, 5, False),
        (Comparator.LE, 5, 5, True),
        (Comparator.LE, 6, 5, False),
        (Comparator.GT, 2.5, 2, True),
        (Comparator.LT, date(2024, 1, 1), date(2024, 3, 15), True),
        (Comparator.LT, "apple", "banana", True),
        (Comparator.EQ, "Alice", "alice", False),
    ],
)
def test_comparator_compare(comparator, left, right, expected):
    assert comparator.compare(left, right) is expected


# ------------------------------------------------------------------- parsing

@pytest.mark.parametrize(
    "expression, comparator",
    [
        ("Age == 30", Comparator.EQ),
        ("Age != 30", Comparator.NE),
        ("Age > 30", Comparator.GT),
        ("Age >= 30", Comparator.GE),
        ("Age < 30", Comparator.LT),
        ("Age <= 30", Comparator.LE),
    ],
)
def test_parse_all_comparators(expression, comparator):
    assert FilterQuery.parse(expression) == FilterQuery("Age", comparator, "30")


@pytest.mark.parametrize(
    "expression",
    ["Age>=30", "Age >=30", "Age>= 30", "  Age   >=   30  ", "\tAge >= 30\n"],
)
def test_parse_ignores_whitespace_around_parts(expression):
    assert FilterQuery.parse(expression) == FilterQuery("Age", Comparator.GE, "30")


def test_parse_attribute_name_with_spaces():
    assert FilterQuery.parse("First Name == John") == FilterQuery("First Name", Comparator.EQ, "John")


def test_parse_value_with_spaces():
    assert FilterQuery.parse("Name == John Doe") == FilterQuery("Name", Comparator.EQ, "John Doe")


@pytest.mark.parametrize("expression", ['Name == "John Doe"', "Name == 'John Doe'"])
def test_parse_quoted_value_is_taken_without_quotes(expression):
    assert FilterQuery.parse(expression).raw_value == "John Doe"


def test_parse_empty_quoted_value_is_an_empty_string():
    assert FilterQuery.parse('Name == ""').raw_value == ""


@pytest.mark.parametrize("value", ["a>b", "x=y", "Hello!", "<tag>"])
def test_parse_value_may_contain_comparator_characters(value):
    query = FilterQuery.parse(f"Note == {value}")
    assert query.attribute == "Note"
    assert query.comparator is Comparator.EQ
    assert query.raw_value == value


def test_parse_keeps_value_as_raw_text():
    assert FilterQuery.parse("joined > 2024-03-15").raw_value == "2024-03-15"


def test_parse_returns_graph_query():
    assert isinstance(FilterQuery.parse("Age > 1"), GraphQuery)


# ------------------------------------------------------------- syntax errors

@pytest.mark.parametrize("expression", ["", "   ", "\t\n", None, 30])
def test_parse_empty_or_non_string_raises(expression):
    with pytest.raises(InvalidQueryError, match="must not be empty"):
        FilterQuery.parse(expression)


@pytest.mark.parametrize("expression", ["Age 30", "Age", "just some text"])
def test_parse_without_comparator_raises(expression):
    with pytest.raises(InvalidQueryError, match="Invalid filter syntax"):
        FilterQuery.parse(expression)


@pytest.mark.parametrize(
    "expression, symbol",
    [
        ("Age = 30", "="),
        ("Age => 30", "=>"),
        ("Age =< 30", "=<"),
        ("Age <> 30", "<>"),
        ("Age === 30", "==="),
        ("Age ! 30", "!"),
        ("Age>>30", ">>"),
    ],
)
def test_parse_unknown_comparator_raises(expression, symbol):
    with pytest.raises(InvalidQueryError, match="Unknown comparator") as error:
        FilterQuery.parse(expression)
    assert f"'{symbol}'" in str(error.value)
    assert error.type is InvalidQueryError  # a syntax problem, not a type problem


@pytest.mark.parametrize("expression", ["> 30", "== abc", "  >= 5"])
def test_parse_missing_attribute_raises(expression):
    with pytest.raises(InvalidQueryError, match="Attribute name is missing"):
        FilterQuery.parse(expression)


@pytest.mark.parametrize("expression", ["Age >", "Age >= ", "Age==", "Age ==   "])
def test_parse_missing_value_raises(expression):
    with pytest.raises(InvalidQueryError, match="Value is missing"):
        FilterQuery.parse(expression)


# --------------------------------------------------------- value conversion

def test_convert_to_int():
    query = FilterQuery.parse("Age > 25")
    assert query.convert_value_for(30) == 25
    assert isinstance(query.convert_value_for(30), int)


@pytest.mark.parametrize("raw, expected", [("1.5", 1.5), ("2", 2.0), ("-0.5", -0.5), ("1e3", 1000.0)])
def test_convert_to_float(raw, expected):
    value = FilterQuery.parse(f"Height >= {raw}").convert_value_for(1.75)
    assert value == expected
    assert isinstance(value, float)


def test_convert_to_date():
    query = FilterQuery.parse("joined < 2024-03-15")
    assert query.convert_value_for(date(2020, 1, 1)) == date(2024, 3, 15)


def test_convert_to_str_keeps_the_text():
    assert FilterQuery.parse("Name == 25").convert_value_for("Alice") == "25"


@pytest.mark.parametrize(
    "raw, current_value, type_name",
    [
        ("abc", 30, "int"),
        ("3.5", 30, "int"),
        ("", 30, "int"),
        ("abc", 1.75, "float"),
        ("15.03.2024", date(2024, 1, 1), "date"),
        ("2024-13-45", date(2024, 1, 1), "date"),
        ("30", date(2024, 1, 1), "date"),
    ],
)
def test_convert_wrong_type_raises_filter_type_error(raw, current_value, type_name):
    query = FilterQuery("Attr", Comparator.EQ, raw)
    with pytest.raises(FilterTypeError) as error:
        query.convert_value_for(current_value)
    message = str(error.value)
    assert "Attr" in message
    assert type_name in message


def test_filter_type_error_is_an_invalid_query_error():
    assert issubclass(FilterTypeError, InvalidQueryError)