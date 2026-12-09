"""Runs every case of tests/cases.py and compares stdout lines and exit code."""

import pytest

from tests.cases import CASES, Case
from tests.harness import run_case


@pytest.mark.parametrize("case", CASES, ids=[case.id for case in CASES])
def test_case(case: Case) -> None:
    """Observed stdout lines and exit code must equal the expected ones."""
    stdout, exit_code = run_case(case)
    assert stdout == case.expected_stdout
    assert exit_code == case.expected_exit
