"""Show how optional keys and merged declarations behave in checker and runtime.

`optional_keys_check.py` is the checker view: `total=False` with `Required`,
`NotRequired`, and inheritance merging, plus the lines mypy rejects. This
script prints that report first, then inspects the same declarations at
runtime, where `__required_keys__` and `__optional_keys__` record which keys
the checker treats as optional and a missing key is still a plain `KeyError`.

Run with `python optional_keys.py`.
"""

import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NotRequired, Required, TypedDict, get_type_hints

DEMO_DIR = Path(__file__).parent
CHECK_SOURCE = "optional_keys_check.py"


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


class DraftState(Reply, total=False):
    """total=False on a subclass only makes `draft` optional, not base keys."""

    draft: str


def run_mypy(source: str, cache_dir: str) -> None:
    """Print what mypy reports for one source file.

    The cache directory sits in a temporary folder so the topic folder stays
    free of `.mypy_cache`.
    """
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "mypy",
            "--cache-dir",
            cache_dir,
            source,
        ],
        cwd=DEMO_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    print(completed.stdout.strip())
    print()


def ex_checker_report() -> None:
    """Run mypy on the file that declares the optional keys and the mistakes.

    Each error maps to one rule: `Required` keeps `step` mandatory under
    `total=False`, optionally missing keys still must be spelled right and
    typed, a merged declaration still needs its required keys, and two bases
    that disagree about requiredness cannot be merged.
    """
    print("=== mypy: optional keys and merged declarations ===")
    with tempfile.TemporaryDirectory() as cache_dir:
        run_mypy(CHECK_SOURCE, cache_dir)


def ex_total_false() -> None:
    """Show that total=False makes every key optional except Required ones.

    At runtime the class records which keys the checker treats as required,
    and reading a missing optional key is not prevented: it raises `KeyError`
    just like any other dict, so callers must use `in` or `.get()`.
    """
    print("=== total=False: all optional, Required pulls one back ===")
    state: ChatState = {"step": 1, "draft": "写一半"}
    print(f"__total__          -> {ChatState.__total__}")
    print(f"__required_keys__  -> {sorted(ChatState.__required_keys__)}")
    print(f"__optional_keys__  -> {sorted(ChatState.__optional_keys__)}")
    print(f'"messages" in state -> {"messages" in state}')
    try:
        state["messages"]
    except KeyError as error:
        print(f'state["messages"]  -> KeyError: {error}')
    print(f'state.get("messages", []) -> {state.get("messages", [])}')
    print()


def ex_not_required() -> None:
    """Show that NotRequired marks one key optional in a required declaration.

    `Reply` keeps its other keys required. The wrapper lives only in the
    annotation: runtime access still raises `KeyError`, and
    `get_type_hints(..., include_extras=True)` is what preserves it.
    """
    print("=== NotRequired: one optional key in a required declaration ===")
    reply: Reply = {"messages": ["你好"], "step": 1}
    print(f"__required_keys__  -> {sorted(Reply.__required_keys__)}")
    print(f"__optional_keys__  -> {sorted(Reply.__optional_keys__)}")
    print(f'"note" in reply     -> {"note" in reply}')
    try:
        reply["note"]
    except KeyError as error:
        print(f'reply["note"]      -> KeyError: {error}')
    print(f'reply.get("note")  -> {reply.get("note")!r}')
    hints = get_type_hints(Reply, include_extras=True)
    print(f"get_type_hints(include_extras=True)['note'] -> {hints['note']}")
    print(f"get_type_hints(Reply)['note']               -> {get_type_hints(Reply)['note']}")
    print()


def ex_merging() -> None:
    """Show that inheritance merges keys and keeps each key's requiredness.

    `RunState` unites `Reply`, `Audit` and `role`: required keys come from
    `Reply` and the class body, optional keys come from `Audit`, and the
    runtime sets agree with the checker. A subclass-level `total=False`
    (`DraftState`) only affects the keys added in that class body.
    """
    print("=== inheritance: merged keys keep their own requiredness ===")
    print(f"RunState  __required_keys__ -> {sorted(RunState.__required_keys__)}")
    print(f"RunState  __optional_keys__ -> {sorted(RunState.__optional_keys__)}")
    state: RunState = {"messages": ["你好"], "step": 1, "role": "agent"}
    print(f"state keys        -> {sorted(state)}  (trace_id omitted)")
    print(f"type(state)       -> {type(state)}  (still a plain dict)")
    print(f"DraftState __required_keys__ -> {sorted(DraftState.__required_keys__)}")
    print(f"DraftState __optional_keys__ -> {sorted(DraftState.__optional_keys__)}")
    print()


def main() -> None:
    """Run each example step in order."""
    ex_checker_report()
    ex_total_false()
    ex_not_required()
    ex_merging()


if __name__ == "__main__":
    main()
