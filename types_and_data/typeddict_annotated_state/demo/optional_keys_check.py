"""Input to `optional_keys.py`: checker rules for optional keys and merging.

Three declarations cover the three ways a `TypedDict` key becomes optional:

- `ChatState` sets `total=False` for every key, then pulls `step` back with
  `Required`.
- `Reply` stays fully required and marks only `note` with `NotRequired`.
- `RunState` merges `Reply` and `Audit` by inheritance.

The deliberate mistakes below show what the checker still rejects: a missing
required key, an unknown key, a wrong value type, a missing key in a merged
declaration, and two bases that disagree about whether a key is required.
"""

from typing import NotRequired, Required, TypedDict


class ChatState(TypedDict, total=False):
    """Every key optional by default; `step` is required again via Required."""

    messages: list[str]
    draft: str
    step: Required[int]


class Reply(TypedDict):
    """Fully required except `note`, which NotRequired makes optional."""

    messages: list[str]
    step: int
    note: NotRequired[str]


class Audit(TypedDict, total=False):
    """Audit keys are all optional, so a merged state can omit them."""

    trace_id: str


class RunState(Reply, Audit):
    """Merged declaration: keys are the union, requiredness kept per source."""

    role: str


# `step` is Required in ChatState, so leaving it out is reported.
missing_required: ChatState = {"draft": "写一半"}

# An optional key still has to be spelled right and carry the declared type.
unknown_key: ChatState = {"step": 1, "nope": 1}


def set_draft(state: ChatState) -> None:
    """Write a wrong value type into an optional key."""
    state["draft"] = 123


# `role` is required in RunState; `trace_id` from Audit may be omitted.
merged_ok: RunState = {"messages": [], "step": 0, "role": "agent"}
merged_missing: RunState = {"messages": [], "step": 0}


# Two bases disagree on `messages`: optional via ChatState, required via Reply.
class ConflictState(ChatState, Reply):
    """Invalid merge: mypy reports the required/optional clash."""


# Redefining a base key with an incompatible type is rejected too.
class WrongTypeState(Reply):
    """Invalid override: `step` is int in Reply and str here."""

    step: str

