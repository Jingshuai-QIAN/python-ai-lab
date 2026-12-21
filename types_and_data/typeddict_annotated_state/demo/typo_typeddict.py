"""The same state with a `TypedDict` declaration: the checker flags each typo.

The functions are line-for-line the same as in `typo_plain_dict.py`; the only
difference is the `State` declaration above them. This file is input to
`typo_comparison.py`.
"""

from typing import TypedDict


class State(TypedDict):
    """A declared shape: keys fixed, value types fixed, no runtime check."""

    messages: list[str]
    step: int


state: State = {"messages": ["你好"], "step": 1}


def read_typo() -> list[str]:
    """Read through a misspelled key."""
    return state["mesages"]


def write_typo() -> None:
    """Write through a misspelled key."""
    state["mesages"] = ["新消息"]
