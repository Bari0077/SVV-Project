"""Test cases for unitconv. The list is filled in by teammate B."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    """One test case, run in-process through unitconv.main."""

    id: str                    # "TC01"
    argv: list[str]            # arguments without program name; use the literal "{FILE}" where the FILE path goes
    expected_stdout: list[str] # exact lines, without "\n"
    expected_exit: int
    file_content: str | None = None  # text written to a temporary file when the case uses -f
    as_script: bool = False  # True: run unitconv.py as a script (__main__) instead of calling main()


CASES: list[Case] = []
