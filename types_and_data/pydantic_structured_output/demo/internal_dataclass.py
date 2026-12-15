"""Keep a dataclass where the data is trusted, and see where that stops.

Contrast to `parse_with_pydantic.py`: the same four `Book` fields, but the data
is built inside this program from values the code itself owns, so a dataclass
gives attribute access and a readable repr with no runtime validation layer.
The last step sends that same shape across a text boundary (`CLEAN_RESPONSE`),
where a dataclass stops being enough because `__init__` checks no types.

Run with `python internal_dataclass.py`.
"""

import json
from dataclasses import dataclass

from sample_responses import CLEAN_RESPONSE


@dataclass(frozen=True)
class Book:
    """One book built from data this program already owns.

    A dataclass generates `__init__` and `__repr__` from the annotations but
    performs no runtime validation: `Book(year="2016")` would be accepted.
    That is acceptable here only because every caller in this file passes
    typed literals, which static type checkers verify before the program runs.

    Fields match `parse_with_pydantic.Book` so the two files are comparable.
    """

    title: str
    author: str
    year: int
    publisher: str


# The trusted source: literals written in this file. The type of `year` is
# settled at the call site, with no text decoding in between.
DEFAULT_BOOK = Book(
    title="Python 编程",
    author="Mark Lutz",
    year=2016,
    publisher="O'Reilly Media",
)


def ex_trusted_literal() -> None:
    """Show the dataclass working with no validation step at all.

    The literal call is the whole contract: `year` arrives as an int because
    the code says `2016`, so arithmetic works and no check has to run.
    """
    print("=== book from a literal in this file ===")
    book = DEFAULT_BOOK
    print(book)
    print("year + 1 ->", book.year + 1)
    print()


def ex_boundary_breaks_dataclass() -> None:
    """Show the same dataclass silently accepting a decoded text payload.

    `CLEAN_RESPONSE` is JSON text with `"year": "2016"`. `json.loads` hands
    back a str, and `Book.__init__` stores it without complaint because a
    dataclass checks no types at runtime. The break surfaces later at the
    arithmetic, exactly as in `parse_manually.py`; pydantic would reject it
    at the boundary instead.
    """
    print("=== same dataclass fed across a text boundary ===")
    raw = json.loads(CLEAN_RESPONSE)
    book = Book(**raw)
    print(book)
    print("year type ->", type(book.year).__name__)
    assert isinstance(book.year, str)
    try:
        book.year + 1
    except TypeError as error:
        print(type(error).__name__, "->", error, "(no validation layer caught it)")
    print()


def main() -> None:
    """Run each example step in order."""
    ex_trusted_literal()
    ex_boundary_breaks_dataclass()


if __name__ == "__main__":
    main()
