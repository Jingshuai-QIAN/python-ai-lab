"""Show that `Annotated` metadata never changes the type it is attached to.

Two views of the same fact. In the checker view, `Annotated[str, "说明"]`,
`Annotated[str, check_range]` and `str` are interchangeable, and only a
different base type is reported. In the runtime view, each metadata object is
kept untouched in `__metadata__` and can be fetched back by identity, while
`get_type_hints` drops the wrapper unless `include_extras=True`.

Run with `python metadata_is_transparent.py`.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Annotated, TypedDict, get_type_hints

DEMO_DIR = Path(__file__).parent
CHECK_SOURCE = "metadata_check.py"


def check_range(value: str) -> None:
    """Stand-in for a validation callback stored as metadata."""


LIMITS = {"max": 5}


class Field(TypedDict):
    """Three fields with the same base type and different metadata."""

    title: Annotated[str, "窗口标题"]
    label: Annotated[str, check_range]
    note: Annotated[str, 1, LIMITS]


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


def ex_checker_view() -> None:
    """Run mypy on the three-metadata file and read its single error.

    The function metadata, the string metadata and the number-plus-dict
    metadata pass wherever `str` or another metadata variant is expected. The
    only reported line is the one that changes the base type to `int`.
    """
    print("=== mypy: metadata is invisible, base type is not ===")
    with tempfile.TemporaryDirectory() as cache_dir:
        run_mypy(CHECK_SOURCE, cache_dir)


def format_metadata(metadata: tuple[object, ...]) -> str:
    """Render metadata with function names instead of memory addresses."""
    parts = [
        f"<function {getattr(item, '__name__', 'callable')}>" if callable(item) else repr(item)
        for item in metadata
    ]
    # Keep the trailing comma so a one-element tuple still prints as a tuple.
    body = ", ".join(parts) + ("," if len(parts) == 1 else "")
    return f"({body})"


def ex_runtime_metadata() -> None:
    """Show that every metadata object comes back unchanged.

    `get_type_hints(..., include_extras=True)` keeps the wrapper: its
    `__origin__` is still `str` and `__metadata__` holds the original objects,
    so the function and the dict compare identical. Without `include_extras`
    the wrapper is stripped and only `str` remains.
    """
    print("=== runtime: metadata comes back as-is ===")
    hints = get_type_hints(Field, include_extras=True)
    for name, hint in hints.items():
        print(f"{name}: base={hint.__origin__!r}, metadata={format_metadata(hint.__metadata__)}")
    print(f"check_range kept by identity -> {hints['label'].__metadata__[0] is check_range}")
    print(f"LIMITS kept by identity      -> {hints['note'].__metadata__[1] is LIMITS}")
    print()

    plain = get_type_hints(Field)
    print(f"get_type_hints(Field)        -> {plain}")
    print(f"all stripped to str          -> {all(hint is str for hint in plain.values())}")
    print(f"Annotated[str, ...] is str   -> {hints['title'] is str}  (runtime wrapper is its own object)")
    print()


def main() -> None:
    """Run each example step in order."""
    ex_checker_view()
    ex_runtime_metadata()


if __name__ == "__main__":
    main()
