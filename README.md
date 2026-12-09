# unitconv (SVV, Group 05)

Implementation of `unitconv` from Group 19's specification (`docs/spec.md`), tested with white-box testing (100% branch coverage).

Setup: `uv sync`

Run: `uv run python unitconv.py [-d N] VALUE FROM TO` (also `-f FILE`, `-l`, `-h`)

Tests and coverage:

    uv run coverage run -m pytest
    uv run coverage report
    uv run coverage html
    uv run coverage json
    uv run python run_cases.py
