#!/usr/bin/env python3
"""Shared isolated runner for the R07 course checks."""

from __future__ import annotations

import hashlib
import os
import os
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Callable


def repository_root(start: Path) -> Path:
    for candidate in [start, *start.parents]:
        if (candidate / "config.json").is_file() and (candidate / "bin/validate_one_exercise").is_file():
            return candidate
    raise RuntimeError(f"Could not locate repository root from {start}")


def exercise_config(repo: Path, slug: str) -> tuple[Path, dict]:
    exercise = repo / "exercises" / "practice" / slug
    config_path = exercise / ".meta" / "config.json"
    if not config_path.is_file():
        raise FileNotFoundError(config_path)
    config = json.loads(config_path.read_text())
    for key in ("solution", "test", "example"):
        if not config.get("files", {}).get(key):
            raise ValueError(f"{config_path}: files.{key}[0] is required")
    return exercise, config


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def learner_hashes(exercise: Path, config: dict) -> dict[str, str]:
    result = {}
    for relative in config["files"]["solution"]:
        path = exercise / relative
        result[relative] = sha256(path) if path.is_file() else "MISSING"
    return result


def _make_scratch(repo: Path, slug: str, destination: Path) -> tuple[Path, dict]:
    exercise, config = exercise_config(repo, slug)
    scratch_exercise = destination / "exercises" / "practice" / slug
    scratch_exercise.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(exercise, scratch_exercise, dirs_exist_ok=True)
    (destination / "bin").mkdir(parents=True, exist_ok=True)
    shutil.copy2(repo / "bin/validate_one_exercise", destination / "bin/validate_one_exercise")
    shutil.copy2(repo / "config.json", destination / "config.json")
    # Validate the maintained reference, never the learner's unfinished solution.
    reference = scratch_exercise / config["files"]["example"][0]
    for relative in config["files"]["solution"]:
        shutil.copy2(reference, scratch_exercise / relative)
    return scratch_exercise, config


def run_validator(repo: Path, slug: str, *, expected_success: bool = True,
                  mutate_example: Callable[[str], str] | None = None,
                  empty_tests: bool = False) -> dict:
    exercise, config = exercise_config(repo, slug)
    with tempfile.TemporaryDirectory(prefix=f"r07-{slug}-") as temp_name:
        scratch_repo = Path(temp_name)
        scratch_exercise, scratch_config = _make_scratch(repo, slug, scratch_repo)
        example = scratch_exercise / scratch_config["files"]["example"][0]
        tests = scratch_exercise / scratch_config["files"]["test"][0]
        if mutate_example is not None:
            original = example.read_text()
            changed = mutate_example(original)
            if changed == original:
                raise AssertionError("Requested mutation did not change the example file")
            example.write_text(changed)
        if empty_tests:
            tests.write_text('# [[ $BATS_RUN_SKIPPED == "true" ]] || skip\n')
        command = ["bash", "bin/validate_one_exercise", f"exercises/practice/{slug}"]
        env = os.environ.copy()\n        env["BATS_RUN_SKIPPED"] = "true"\n        completed = subprocess.run(command, cwd=scratch_repo, env=env, text=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   check=False)
        output = completed.stdout
        counts = [int(value) for value in re.findall(r"(?m)^1\.\.(\d+)\s*$", output)]
        test_count = counts[-1] if counts else len(re.findall(r"(?m)^(?:ok|not ok) \d+\b", output))
        success = completed.returncode == 0
        if success != expected_success:
            raise AssertionError(f"Validator success={success}, expected={expected_success}; exit={completed.returncode}\n{output}")
        result = {"command":" ".join(command),"exit_code":completed.returncode,
                  "test_count":test_count,"output":output,
                  "expected_success":expected_success,"success":success}
    result["scratch_cleaned"] = not scratch_repo.exists()
    return result


def write_evidence(task_dir: Path, report: dict) -> None:
    evidence = task_dir / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    lines = [f"Task: {report.get('task', 'R07')}", f"Result: {report.get('result', 'completed')}"]
    for check in report.get("checks", []):
        lines.extend(["", f"Check: {check.get('name', 'validator')}",
                      f"Exit code: {check.get('exit_code', 'not run')}",
                      f"Test count: {check.get('test_count', 'not available')}",
                      f"Expected success: {check.get('expected_success', 'not specified')}",
                      f"Scratch cleaned: {check.get('scratch_cleaned', 'not applicable')}"])
        if check.get("note"):
            lines.append(f"Note: {check['note']}")
        if check.get("output"):
            lines.extend(["", "Captured output:", check["output"].rstrip()])
    (evidence / "report.txt").write_text("\n".join(lines) + "\n")
