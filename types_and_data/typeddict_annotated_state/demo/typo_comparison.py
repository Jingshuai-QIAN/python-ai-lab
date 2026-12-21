"""Show what a `TypedDict` declaration buys: a checker catches the typo.

`typo_plain_dict.py` and `typo_typeddict.py` hold the same state and make the
same mistake, `"mesages"` instead of `"messages"`, and differ only in the
`State` declaration. mypy reports nothing for the plain dict and points at
both typos in the declared file, each with a "Did you mean" note.

The runtime step closes the other half of the picture: both files behave
exactly the same, so the whole benefit lives at edit time.

Run with `python typo_comparison.py`.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
import tempfile
from pathlib import Path

DEMO_DIR = Path(__file__).parent
SOURCES = ("typo_plain_dict.py", "typo_typeddict.py")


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
    """Run mypy on the undeclared and the declared version of the same code.

    The plain dict produces no diagnostics, because `dict[str, Any]` accepts
    any string key. The `TypedDict` version reports the misspelled read with
    `typeddict-item` and the misspelled write with `typeddict-unknown-key`,
    both with the correct key spelled out.
    """
    print("=== mypy: plain dict vs TypedDict ===")
    with tempfile.TemporaryDirectory() as cache_dir:
        for source in SOURCES:
            print(f"--- {source} ---")
            run_mypy(source, cache_dir)


def ex_runtime_is_identical() -> None:
    """Show that the declaration changes nothing once the code runs.

    Both modules raise the same `KeyError` on the misspelled read and both
    accept the misspelled write as a third key, because the checker's help
    ends where execution begins.
    """
    print("=== runtime: both files behave the same ===")
    for source in SOURCES:
        name = source.removesuffix(".py")
        module = importlib.import_module(name)
        try:
            module.read_typo()
        except KeyError as error:
            print(f"{name}.read_typo() -> KeyError: {error}")
        module.write_typo()
        print(f"{name}.write_typo() -> keys {sorted(module.state)}")
    print()


def main() -> None:
    """Run each example step in order."""
    ex_checker_report()
    ex_runtime_is_identical()


if __name__ == "__main__":
    main()
