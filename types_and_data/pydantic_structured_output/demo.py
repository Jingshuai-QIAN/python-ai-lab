"""Run every script in `demo/` so the topic keeps one entry point.

The scripts stay separate on purpose: `sample_responses.py` shows what the model
actually returns, `parse_manually.py` shows the hand-written parsing that
pydantic replaces, `parse_with_pydantic.py` is the same response handled by
a `BaseModel`, `internal_dataclass.py` is the trusted-source case where a
`dataclass` is enough, `lax_validation.py` walks through the default lax
conversion tables and strict switches, and `optional_fields.py` separates
`Optional[X]` from a field that may be omitted. Keeping this file means `python demo.py`
still works from the topic folder, which is the contract every topic folder in
the repository promises.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

DEMO_DIR = Path(__file__).parent / "demo"
SCRIPTS = (
    "sample_responses.py",
    "parse_manually.py",
    "parse_with_pydantic.py",
    "internal_dataclass.py",
    "lax_validation.py",
    "optional_fields.py",
)


def main() -> None:
    """Run each script in its own process, stopping at the first failure.

    Raises:
        subprocess.CalledProcessError: If a script exits non-zero, which
            includes the failed `assert` inside it.
    """

    for name in SCRIPTS:
        script = DEMO_DIR / name
        # A listed script that is missing would otherwise fail as a confusing
        # child-process error; fail here with the path instead.
        assert script.is_file(), f"missing demo script: {script}"
        print(f"\n########## demo/{name} ##########\n")
        subprocess.run(
            [sys.executable, "-B", str(script)],
            check=True,
            timeout=60,
        )


if __name__ == "__main__":
    main()
