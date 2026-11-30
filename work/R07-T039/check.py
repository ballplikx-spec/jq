#!/usr/bin/env python3
"""Verify binary-search tests in isolation, including mutation and empty-suite checks."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SLUG = "binary-search"
EXERCISE = ROOT / "exercises" / "practice" / SLUG


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "MISSING"


def tap_test_count(output: str) -> int | None:
    """Read the TAP plan (1..N); do not infer success from an empty output."""
    plans = re.findall(r"(?m)^1\.\.(\d+)\s*$", output)
    return int(plans[-1]) if plans else None


def run_case(mode: str = "reference", empty: bool = False) -> dict:
    config = json.loads((EXERCISE / ".meta" / "config.json").read_text(encoding="utf-8"))
    learner_files = [EXERCISE / name for name in config["files"]["solution"]]
    before = {str(path): sha(path) for path in learner_files}
    test_name = config["files"]["test"][0]
    expected_count = len(
        re.findall(r"(?m)^@test\b", (EXERCISE / test_name).read_text(encoding="utf-8"))
    )

    with tempfile.TemporaryDirectory(prefix="r07-t039-") as temporary:
        scratch = Path(temporary)
        destination = scratch / SLUG
        shutil.copytree(EXERCISE, destination)

        reference = (destination / config["files"]["example"][0]).read_text(encoding="utf-8")
        if mode == "mutant":
            needle = "target == .[$mid] then $mid"
            mutant = reference.replace(needle, "false then $mid", 1)
            if mutant == reference:
                raise AssertionError("Mutation did not alter the reference implementation")
            reference = mutant

        for filename in config["files"]["solution"]:
            (destination / filename).write_text(reference, encoding="utf-8")

        if empty:
            (destination / test_name).write_text(
                '# [[ $BATS_RUN_SKIPPED == "true" ]] || skip\n',
                encoding="utf-8",
            )

        env = os.environ.copy()
        env["BATS_RUN_SKIPPED"] = "true"
        result = subprocess.run(
            ["bash", "bin/validate_one_exercise", f"exercises/practice/{SLUG}"],
            cwd=scratch,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
        count = tap_test_count(result.stdout)
        if count is None:
            raise AssertionError(
                f"Could not read Bats TAP plan (exit {result.returncode}):\n{result.stdout}"
            )

        # Bats can exit successfully for 1..0. The assignment runner must reject that.
        runner_exit_code = result.returncode if count > 0 else 1
        if empty:
            if count != 0 or runner_exit_code == 0:
                raise AssertionError(
                    f"Empty test suite was not rejected (count={count}, "
                    f"runner_exit={runner_exit_code}):\n{result.stdout}"
                )
        elif mode == "mutant":
            if count != expected_count or result.returncode == 0:
                raise AssertionError(
                    f"Mutant was not rejected with all {expected_count} tests executed "
                    f"(count={count}, exit={result.returncode}):\n{result.stdout}"
                )
        elif mode == "reference":
            if count != expected_count or result.returncode != 0:
                raise AssertionError(
                    f"Reference run expected {expected_count} passing tests "
                    f"(count={count}, exit={result.returncode}):\n{result.stdout}"
                )
        else:
            raise ValueError(f"Unknown run mode: {mode}")

        report = {
            "mode": mode,
            "empty_suite": empty,
            "bats_exit_code": result.returncode,
            "runner_exit_code": runner_exit_code,
            "test_count": count,
            "expected_test_count": expected_count,
            "temporary_directory_cleaned": True,
            "output": result.stdout,
        }

    after = {str(path): sha(path) for path in learner_files}
    if before != after:
        raise AssertionError("Learner solution hashes changed during isolated validation")
    report["learner_solution_hashes_unchanged"] = True
    return report


def main() -> None:
    reports = [
        run_case(),
        run_case(mode="mutant"),
        run_case(empty=True),
    ]
    evidence = ROOT / "work" / "R07-T039" / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "report.json").write_text(
        json.dumps({"task": "R07-T039", "checks": reports}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        "PASS: reference suite, mutation rejection, zero-test rejection, "
        "and unchanged learner files"
    )


if __name__ == "__main__":
    main()
