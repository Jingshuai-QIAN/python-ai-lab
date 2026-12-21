"""Run every script in `demo/` so the topic keeps one entry point.

The scripts stay separate on purpose: `typo_comparison.py` runs mypy on a
plain dict and a `TypedDict` version of the same code to show which typos a
checker catches, `no_runtime_validation.py` shows the limit of the
declaration once the program runs, and `metadata_is_transparent.py` shows
that `Annotated` metadata changes neither the checker's type nor the objects
stored in `__metadata__`; `optional_keys.py` shows `total=False` with
`Required`, `NotRequired`, and inheritance merging of several `TypedDict`
declarations. Keeping this file means `python demo.py`
still works from the topic folder, which is the contract every topic folder in
the repository promises.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

DEMO_DIR = Path(__file__).parent / "demo"
SCRIPTS = (
    "typo_comparison.py",
    "no_runtime_validation.py",
    "metadata_is_transparent.py",
    "optional_keys.py",
)


def main() -> None:
    """Run each script in its own process, stopping at the first failure.

    Raises:
        subprocess.CalledProcessError: If a script exits non-zero.
    """

    for name in SCRIPTS:
        script = DEMO_DIR / name
        # A listed script that is missing would otherwise fail as a confusing
        # child-process error; fail here with the path instead.
        assert script.is_file(), f"missing demo script: {script}"
        print(f"\n########## demo/{name} ##########\n", flush=True)
        subprocess.run(
            [sys.executable, "-B", str(script)],
            check=True,
            timeout=120,
        )


if __name__ == "__main__":
    main()
