"""Runs all test cases and prints the results as a Markdown table (also written to results.md)."""

from tests.cases import CASES
from tests.harness import run_case

RESULTS_FILE = "results.md"
TABLE_HEADER = [
    "| Test case ID | Expected output | Observed output | Failure (Yes/No) |",
    "|---|---|---|---|",
]


def code_span(text: str) -> str:
    """Wrap text in backticks for Markdown, using double backticks if it contains one."""
    if "`" in text:
        return f"`` {text} ``"
    return f"`{text}`"


def format_cell(lines: list[str], exit_code: int) -> str:
    """Format stdout lines and exit code as one table cell, escaping '|'."""
    parts = [code_span(line) for line in lines] + [f"(exit {exit_code})"]
    return "<br>".join(parts).replace("|", "\\|")


def build_table() -> tuple[list[str], int]:
    """Run every case and return the table rows and the number of failures."""
    rows = list(TABLE_HEADER)
    failures = 0
    for case in CASES:
        stdout, exit_code = run_case(case)
        failed = stdout != case.expected_stdout or exit_code != case.expected_exit
        failures += failed
        expected = format_cell(case.expected_stdout, case.expected_exit)
        observed = format_cell(stdout, exit_code)
        rows.append(f"| {case.id} | {expected} | {observed} | {'Yes' if failed else 'No'} |")
    return rows, failures


def main() -> None:
    """Print the results table and summary, and write them to results.md."""
    rows, failures = build_table()
    summary = f"{len(CASES)} test cases, {failures} failures"
    text = "\n".join(rows + ["", summary]) + "\n"
    print(text, end="")
    with open(RESULTS_FILE, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)


if __name__ == "__main__":
    main()
