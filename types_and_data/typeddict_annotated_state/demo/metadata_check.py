"""Input to `metadata_is_transparent.py`: what the checker sees of metadata.

Three fields share the base type `str` and carry different metadata: a
string, a function, and a number plus a dict. Passing them to each other or
to a plain `str` parameter is accepted, because a checker compares base types
only and never inspects metadata. The last line has a different base type on
purpose, so mypy reports exactly one error and it is about `int` vs `str`.
"""

from typing import Annotated, TypedDict


def check_range(value: str) -> None:
    """Stand-in for a validation callback stored as metadata."""


class Field(TypedDict):
    """Three fields with the same base type and different metadata."""

    title: Annotated[str, "窗口标题"]
    label: Annotated[str, check_range]
    note: Annotated[str, 1, {"max": 5}]


def show(text: str) -> None:
    """Accept a plain `str`."""


def show_range(text: Annotated[str, check_range]) -> None:
    """Accept a `str` carrying the `check_range` metadata."""


state: Field = {"title": "标题", "label": "范围", "note": "说明"}

# `show` accepts a plain `str`; the argument carries function metadata, but the
# checker only compares base types, so the call type-checks.
show(state["label"])

# `show_range` declares `Annotated[str, check_range]`; the argument carries
# string metadata instead, yet both base types are `str`, so it type-checks.
show_range(state["title"])

state["title"] = state["note"]  # different metadata on both sides, both str

# The only error mypy reports: the metadata below is ignored, the base type is not.
bad: Annotated[int, "数字"] = state["title"]
