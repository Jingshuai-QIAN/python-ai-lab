"""The same state without a declaration: every key is accepted.

`dict[str, Any]` says the keys are strings and the values are anything, so a
type checker has nothing to compare `"mesages"` against and stays silent on
both lines. This file is input to `typo_comparison.py`.
"""

from typing import Any

state: dict[str, Any] = {"messages": ["你好"], "step": 1}


def read_typo() -> Any:
    """Read through a misspelled key; a checker cannot see the typo."""
    return state["mesages"]


def write_typo() -> None:
    """Write through a misspelled key; `dict[str, Any]` accepts it."""
    state["mesages"] = ["新消息"]
