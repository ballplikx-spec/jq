#!/usr/bin/env python3
"""Validate the hello-world exercise and its single canonical contract case."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "course_checks"))
from _runner import repository_root, run_validator, write_evidence

ROOT = repository_root(ROOT)
SLUG = "hello-world"


def main() -> int:
    result = run_validator(ROOT, SLUG, expected_success=True)
    if not result.get("scratch_cleaned"):
        raise AssertionError("Validator scratch directory was not cleaned")
    if result["test_count"] != 1:
        raise AssertionError(f"Expected exactly one Say Hi! test, got {result['test_count']}")
    if "Say Hi!" not in result["output"]:
        raise AssertionError("The generated test output did not identify the Say Hi! case")
    result["name"] = "hello-world validator"
    result["note"] = (
        "The canonical case supplies an empty JSON object and expects the literal "
        "string Hello, World!; jq -r emits it without JSON quotes."
    )
    report = {"task": "R07-T040", "result": "completed", "checks": [result]}
    write_evidence(Path(__file__).resolve().parent, report)
    print(result["output"])
    print("PASS: Say Hi! contract verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
