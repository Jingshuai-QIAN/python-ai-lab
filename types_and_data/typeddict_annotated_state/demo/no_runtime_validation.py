"""Show the limit of a `TypedDict` declaration: the runtime ignores it.

`State` says `messages` is a `list[str]` and `step` is an `int`, but a
`TypedDict` is a plain `dict` at runtime. Assigning a string to `step` and
writing a misspelled key both pass without a single check, so the declaration
cannot stand in for validation of external input.

Run with `python no_runtime_validation.py`.
"""

from typing import TypedDict


class State(TypedDict):
    """A declared shape: keys fixed, value types fixed, no runtime check."""

    messages: list[str]
    step: int


def new_state() -> State:
    """Build a state that matches the declaration."""
    return {"messages": ["你好"], "step": 1}


def read_messages(state: State) -> list[str]:
    """Read through the declared key, the way the rest of the program does."""
    return state["messages"]


def ex_wrong_value_type_accepted() -> None:
    """Show that a wrong value type is stored as-is, with no error.

    A checker would reject both assignments, because `step` is `int` and
    `messages` is `list[str]`. At runtime the dict takes whatever it is given,
    and the mismatch only shows up later in the code that uses the value.
    """
    print("=== wrong value type: stored as-is ===")
    state = new_state()
    state["step"] = "1"
    state["messages"] = "不是列表"
    print(f'state["step"]      -> {state["step"]!r} ({type(state["step"]).__name__})')
    print(
        f'state["messages"]  -> {state["messages"]!r}'
        f" ({type(state['messages']).__name__})"
    )
    print(f"type(state)        -> {type(state)}  (a plain dict)")
    print()


def ex_misspelled_write_becomes_new_key() -> None:
    """Show that a misspelled assignment adds a second key nobody reads.

    The declaration says there is one message list. The assignment creates a
    second one, so the state ends up with three keys, the reader keeps
    returning the original list, and no error is raised anywhere. A checker
    flags the line; Python does not.
    """
    print("=== misspelled write: silent extra key ===")
    state = new_state()
    state["mesages"] = ["新消息"]  # a checker flags this line; Python accepts it
    print(f'after state["mesages"] = ["新消息"] -> keys {sorted(state)}')
    print(f"read_messages(state) (declared key) -> {read_messages(state)}")
    print(f'state["mesages"] (written key)      -> {state["mesages"]}')
    print(f"len(state) -> {len(state)}  (was 2 before the write)")
    print()


def main() -> None:
    """Run each example step in order."""
    ex_wrong_value_type_accepted()
    ex_misspelled_write_becomes_new_key()


if __name__ == "__main__":
    main()
