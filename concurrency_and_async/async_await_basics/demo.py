"""Run the comparison of ordinary and coroutine function calls."""

from pathlib import Path
from runpy import run_path


if __name__ == "__main__":
    run_path(str(Path(__file__).parent / "demo" / "compare_calls.py"), run_name="__main__")
