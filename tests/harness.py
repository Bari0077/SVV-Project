"""Runs one test case in-process (unitconv.main or the script's __main__ block) and captures stdout."""

import contextlib
import io
import os
import runpy
import sys
import tempfile

import unitconv
from tests.cases import Case

FILE_PLACEHOLDER = "{FILE}"
SCRIPT_PATH = "unitconv.py"


def write_temp_file(content: str) -> str:
    """Write content to a new temporary file (ASCII, LF kept exactly) and return its path."""
    with tempfile.NamedTemporaryFile(
        "w", encoding="ascii", newline="", suffix=".txt", delete=False
    ) as file:
        file.write(content)
        return file.name


def split_stdout(text: str) -> list[str]:
    """Split captured stdout into lines without the final newline."""
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    return lines


def run_as_script(argv: list[str]) -> int:
    """Run unitconv.py as __main__ with sys.argv set to argv; return SystemExit.code."""
    saved_argv = sys.argv
    sys.argv = [SCRIPT_PATH, *argv]
    try:
        runpy.run_path(SCRIPT_PATH, run_name="__main__")
    except SystemExit as exit_signal:
        return exit_signal.code
    finally:
        sys.argv = saved_argv


def run_case(case: Case) -> tuple[list[str], int]:
    """Run case and return (stdout lines, exit code)."""
    argv = list(case.argv)
    path = None
    if case.file_content is not None:
        path = write_temp_file(case.file_content)
        argv = [arg.replace(FILE_PLACEHOLDER, path) for arg in argv]
    stdout = io.StringIO()
    try:
        with contextlib.redirect_stdout(stdout):
            if case.as_script:
                exit_code = run_as_script(argv)
            else:
                exit_code = unitconv.main(argv)
    finally:
        if path is not None:
            os.remove(path)
    return split_stdout(stdout.getvalue()), exit_code
