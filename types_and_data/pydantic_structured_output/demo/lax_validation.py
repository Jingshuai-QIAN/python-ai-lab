"""Show the default lax validation mode: what pydantic converts and rejects.

Pydantic 2.x validates with `strict=False` by default. Each target type owns a
conversion table that first accepts values of the same type and then tries the
listed conversions; inputs missing from the table still raise a
`ValidationError`. The table only promises the converted value is right, so
the original spelling is not preserved.

The steps walk through the table for `int`, `bool`, and `str`, show where a
silent conversion changes meaning, compare JSON Schema with lax validation,
and close with the three strict switches and the separate semantic layer.

Run with `python lax_validation.py`.
"""

import unicodedata
from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict, Field, ValidationError


def display_width(text: str) -> int:
    """Count terminal columns, so wide CJK characters still align."""
    return sum(
        2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
        for char in text
    )


def row_width(rows: Sequence[tuple[str, str]]) -> int:
    """Return the widest label in a block of `label -> outcome` rows."""
    return max(display_width(label) for label, _ in rows)


def print_rows(
    rows: Sequence[tuple[str, str]],
    width: int | None = None,
) -> None:
    """Print `label -> outcome` rows with every arrow in one column.

    Args:
        rows: Label and outcome pairs in display order.
        width: Column width shared with other blocks; defaults to the widest
            label in `rows`.
    """
    if width is None:
        width = row_width(rows)
    for label, outcome in rows:
        padding = " " * (width - display_width(label))
        print(f"{padding}{label} -> {outcome}")


class Book(BaseModel):
    """A book whose `year` is the only field lax mode can silently convert."""

    title: str
    author: str
    year: int
    publisher: str


class YearBox(BaseModel):
    """One `year: int` field, the target type for the int conversion table."""

    year: int


class FlagBox(BaseModel):
    """One `flag: bool` field, the target type for the bool conversion table."""

    flag: bool


class NameBox(BaseModel):
    """One `name: str` field, the target type for the str conversion table."""

    name: str


class StrictModelBook(BaseModel):
    """Strict mode switched on for the whole model via `ConfigDict(strict=True)`."""

    model_config = ConfigDict(strict=True)

    year: int


class StrictFieldBook(BaseModel):
    """Strict mode switched on for one field via `Field(strict=True)`."""

    year: int = Field(strict=True)


class BoundedYearBook(BaseModel):
    """A year constrained to a plausible range on top of the int type."""

    year: int = Field(ge=1000, le=2100)


class StrictBoundedYearBook(BaseModel):
    """Strict int plus the semantic range, to separate the two layers."""

    year: int = Field(strict=True, ge=1000, le=2100)


class IntId(BaseModel):
    """An identifier stored as int, which drops leading zeros."""

    id: int


class StrId(BaseModel):
    """An identifier stored as str, which keeps the original spelling."""

    id: str


class StrictIntId(BaseModel):
    """An int identifier with strict on, which rejects `"007"` outright."""

    id: int = Field(strict=True)


def ex_int_conversion_table() -> None:
    """Show which inputs `year: int` accepts and which it rejects.

    Decimal literals pass with surrounding whitespace, a leading `+`, or
    underscore grouping. Floats pass only when the fractional part is zero.
    `True` passes because bool is a subclass of int, and `None` or `[1]` are
    not in the table. Every accepted value loses its original spelling.
    """
    print("=== int conversion table ===")
    inputs = [
        "2016",
        " 12 ",
        "+12",
        "1_2",
        "2016.0",
        2016.0,
        "007",
        2016.5,
        "2016.5",
        "2016 年",
        "二〇一六",
        True,
        None,
        [1],
    ]
    rows = []
    for raw in inputs:
        try:
            year = YearBox(year=raw).year
        except ValidationError as error:
            rows.append((repr(raw), f"rejected ({error.errors()[0]['type']})"))
        else:
            rows.append((repr(raw), repr(year)))
    print_rows(rows)
    print()


def ex_bool_conversion_table() -> None:
    """Show that `bool` reads words and 0/1, but rejects 2 and `"2"`.

    The table holds only representations that unambiguously mean true or
    false; an integer outside {0, 1} has no entry.
    """
    print("=== bool conversion table ===")
    rows = []
    for raw in ["true", "false", "yes", "no", "on", "off", "1", "0", 0, 1, 2, "2"]:
        try:
            flag = FlagBox(flag=raw).flag
        except ValidationError as error:
            rows.append((repr(raw), f"rejected ({error.errors()[0]['type']})"))
        else:
            rows.append((repr(raw), repr(flag)))
    print_rows(rows)
    print()


def ex_str_conversion_table() -> None:
    """Show that `str` accepts text and bytes, never numbers or booleans.

    The asymmetry matters: a number written as a string is tolerated by the
    int table, but a number sent to a string field has no entry and fails
    with `string_type`.
    """
    print("=== str conversion table ===")
    rows = []
    for raw in ["x", b"bytes", 123, True]:
        try:
            name = NameBox(name=raw).name
        except ValidationError as error:
            rows.append((repr(raw), f"rejected ({error.errors()[0]['type']})"))
        else:
            rows.append((repr(raw), f"{name!r} ({type(name).__name__})"))
    print_rows(rows)
    print()


def ex_schema_vs_lax() -> None:
    """Show that JSON Schema asks for an integer while lax accepts a string.

    `model_json_schema` states what the prompt asks the model to write: `year`
    is `"type": "integer"`, a JSON number. Validation enforces its own table,
    so the same year arriving as a JSON string still passes. The schema cannot
    tell you whether a response will validate.
    """
    print("=== schema vs lax validation ===")
    payload = (
        '{"title": "深度学习", "author": "Ian Goodfellow",'
        ' "year": "2016", "publisher": "MIT Press"}'
    )
    book = Book.model_validate_json(payload)
    rows = [
        ("schema for `year`", str(Book.model_json_schema()["properties"]["year"])),
        ('validated JSON year="2016"', str(book)),
    ]
    print_rows(rows)
    print()


def ex_silent_conversion_cost() -> None:
    """Show where lax changes meaning instead of just a spelling.

    In `Book`, `title`, `author`, and `publisher` are `str`: a number there
    fails with `string_type`. `year: int` is the one field that converts
    silently, so `True` becomes `1` and `"007"` becomes `7`. Both pass the
    type layer although neither is a plausible year; that is a semantic
    problem the type table does not try to solve.
    """
    print("=== silent conversion in Book ===")
    raw = {
        "title": "深度学习",
        "author": "Ian Goodfellow",
        "publisher": "MIT Press",
    }
    rows = []
    for raw_year in [True, "007"]:
        book = Book.model_validate({**raw, "year": raw_year})
        rows.append((f"year={raw_year!r}", repr(book.year)))

    for field in ("title", "author", "publisher"):
        try:
            Book.model_validate({**raw, "year": 2016, field: 123})
        except ValidationError as error:
            detail = error.errors()[0]
            rows.append(
                (f"{field}=123", f"rejected ({detail['type']}, loc={detail['loc']})")
            )
        else:
            rows.append((f"{field}=123", "accepted"))
    print_rows(rows)
    print()


def ex_strict_switches() -> None:
    """Show the three places strict mode can be turned on.

    Model-level `ConfigDict(strict=True)`, field-level `Field(strict=True)`,
    and per-call `model_validate(..., strict=True)` all reject `"2016"` for an
    int field with `int_type`.
    """
    print("=== three strict switches ===")
    checks = (
        ("ConfigDict(strict=True)", lambda: StrictModelBook(year="2016")),
        ("Field(strict=True)", lambda: StrictFieldBook(year="2016")),
        (
            "model_validate(strict=True)",
            lambda: YearBox.model_validate({"year": "2016"}, strict=True),
        ),
    )
    rows = []
    for label, run_check in checks:
        try:
            result = run_check()
        except ValidationError as error:
            rows.append((label, f"rejected ({error.errors()[0]['type']})"))
        else:
            rows.append((label, str(result)))
    print_rows(rows)
    print()


def ex_type_layer_vs_semantic_layer() -> None:
    """Show that constraints catch what lax lets through.

    `Field(ge=1000, le=2100)` adds the range a year needs. Lax converts `True`
    to `1` and `"007"` to `7`, and the constraint rejects both with
    `greater_than_equal`, while the legitimate `"2016"` still passes. Strict
    only flips the type question: it rejects `"2016"` with `int_type` but does
    not by itself judge whether 2016 is a reasonable year.
    """
    print("=== type layer vs semantic layer ===")
    rows = []
    for raw in [True, "007", "2016", 2016]:
        try:
            year = BoundedYearBook(year=raw).year
        except ValidationError as error:
            rows.append(
                (
                    f"bounded year={raw!r}",
                    f"rejected ({error.errors()[0]['type']})",
                )
            )
        else:
            rows.append((f"bounded year={raw!r}", repr(year)))

    for raw in ["2016", 999]:
        try:
            year = StrictBoundedYearBook(year=raw).year
        except ValidationError as error:
            rows.append(
                (
                    f"strict bounded year={raw!r}",
                    f"rejected ({error.errors()[0]['type']})",
                )
            )
        else:
            rows.append((f"strict bounded year={raw!r}", repr(year)))
    print_rows(rows)
    print()


def ex_identifier_fields() -> None:
    """Show why identifiers carrying leading zeros belong in a `str` field.

    `id: int` turns `"007"` into `7`, so the value no longer matches the
    response and the original spelling leaves no trace. Declaring the field as
    `str` keeps `"007"` and `"978-7"` verbatim, and because pydantic does not
    convert int to str, `7` fails with `string_type`. `Field(strict=True)` on
    an int field rejects `"007"` with `int_type` but still gives it nowhere to
    go; strict int fits only identifiers whose values are pure digits with no
    meaningful leading zeros, such as an auto-increment primary key.
    """
    print("=== identifier fields ===")
    blocks: list[tuple[str, list[tuple[str, str]]]] = []

    int_rows = [
        (f"  {raw_id!r}", repr(IntId(id=raw_id).id)) for raw_id in ["007", 7]
    ]
    blocks.append(("id: int", int_rows))

    str_rows = []
    for raw_id in ["007", "978-7", 7]:
        try:
            stored = StrId(id=raw_id).id
        except ValidationError as error:
            str_rows.append(
                (f"  {raw_id!r}", f"rejected ({error.errors()[0]['type']})")
            )
        else:
            str_rows.append((f"  {raw_id!r}", repr(stored)))
    blocks.append(("id: str", str_rows))

    strict_rows = []
    for raw_id in ["007", 7]:
        try:
            stored = StrictIntId(id=raw_id).id
        except ValidationError as error:
            strict_rows.append(
                (f"  {raw_id!r}", f"rejected ({error.errors()[0]['type']})")
            )
        else:
            strict_rows.append((f"  {raw_id!r}", repr(stored)))
    blocks.append(("id: int = Field(strict=True)", strict_rows))

    width = max(row_width(rows) for _, rows in blocks)
    for header, rows in blocks:
        print(header)
        print_rows(rows, width)
    print()


def main() -> None:
    """Run each example step in order."""
    ex_int_conversion_table()
    ex_bool_conversion_table()
    ex_str_conversion_table()
    ex_schema_vs_lax()
    ex_silent_conversion_cost()
    ex_strict_switches()
    ex_type_layer_vs_semantic_layer()
    ex_identifier_fields()


if __name__ == "__main__":
    main()
