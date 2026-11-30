#!/usr/bin/env python3
"""Check that tournament test generation is reproducible and the reference validates."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXERCISE = "tournament"
GENERATED_TEST = Path("exercises/practice/tournament/test-tournament.bats")
CANONICAL_RELATIVE = Path("exercises/tournament/canonical-data.json")


def run(command: list[str], *, cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    """Run a command and turn failures into actionable diagnostics."""
    result = subprocess.run(
        command,
        cwd=cwd,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            f"Command failed (exit {result.returncode}): {' '.join(command)}\n"
            f"{result.stdout}"
        )
    return result


def copy_project(destination: Path) -> None:
    """Copy the working tree without Git metadata or temporary artifacts."""
    shutil.copytree(
        ROOT,
        destination,
        ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"),
    )


def prepare_specs(cache_home: Path, specs_source: Path) -> tuple[Path, str]:
    """Install one frozen problem-spec snapshot in the cache layout expected by the generator."""
    specs_destination = cache_home / "exercism" / "configlet" / "problem-specifications"
    canonical_source = specs_source / CANONICAL_RELATIVE
    if not canonical_source.is_file():
        raise FileNotFoundError(f"Canonical tournament data not found: {canonical_source}")
    canonical = specs_destination / CANONICAL_RELATIVE
    canonical.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(canonical_source, canonical)
    digest = hashlib.sha256(canonical.read_bytes()).hexdigest()
    return specs_destination, digest


def generator_output(specs_source: Path, work_root: Path) -> tuple[str, str]:
    """Run generation in an isolated project copy and return normalized output and hash."""
    project = work_root / "project"
    cache_home = work_root / "cache"
    copy_project(project)
    _, canonical_sha256 = prepare_specs(cache_home, specs_source)

    env = os.environ.copy()
    env["XDG_CACHE_HOME"] = str(cache_home)
    command = [
        sys.executable,
        "bin/test-generator",
        "--no-pull",
        EXERCISE,
    ]
    run(command, cwd=project, env=env)

    generated = project / GENERATED_TEST
    if not generated.is_file():
        raise RuntimeError(f"Generator did not create expected output: {GENERATED_TEST}")

    content = generated.read_text(encoding="utf-8")
    lines = content.splitlines(keepends=True)
    timestamp_lines = [line for line in lines if line.startswith("# generated on ")]
    if len(timestamp_lines) != 1:
        raise RuntimeError(
            "Expected exactly one '# generated on ...' header; "
            f"found {len(timestamp_lines)}"
        )
    normalized = "".join(
        line for line in lines if not line.startswith("# generated on ")
    )
    return normalized, canonical_sha256


def validate_reference(specs_source: Path, work_root: Path) -> None:
    """Run Bats against the tournament exemplar in an isolated project copy."""
    project = work_root / "project"
    cache_home = work_root / "cache"
    copy_project(project)
    prepare_specs(cache_home, specs_source)

    exercise = project / "exercises" / "practice" / EXERCISE
    config = json.loads(
        (exercise / ".meta" / "config.json").read_text(encoding="utf-8")
    )
    example_path = exercise / config["files"]["example"][0]
    example = example_path.read_text(encoding="utf-8")
    for solution in config["files"]["solution"]:
        (exercise / solution).write_text(example, encoding="utf-8")

    test_file = config["files"]["test"][0]
    expected_count = sum(
        1
        for line in (exercise / test_file).read_text(encoding="utf-8").splitlines()
        if line.startswith("@test ")
    )
    env = os.environ.copy()
    env["XDG_CACHE_HOME"] = str(cache_home)
    env["BATS_RUN_SKIPPED"] = "true"
    result = subprocess.run(
        ["bats", "--tap", test_file],
        cwd=exercise,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    import re
    plans = [
        int(value)
        for value in re.findall(r"(?m)^1\\.\\.(\\d+)\\s*$", result.stdout)
    ]
    actual_count = plans[-1] if plans else None
    if result.returncode != 0 or actual_count != expected_count or expected_count == 0:
        raise RuntimeError(
            "Tournament exemplar validation failed: "
            f"exit={result.returncode}, tests={actual_count}/{expected_count}\\n"
            f"{result.stdout}"
        )


def main() -> int:
    cache_home = Path(
        os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")
    ).expanduser()
    specs_source = cache_home / "exercism" / "configlet" / "problem-specifications"
    canonical = specs_source / CANONICAL_RELATIVE
    if not canonical.is_file():
        print(
            "BLOCKED: canonical problem specifications are missing.\n"
            f"Expected: {canonical}\n"
            "Install or update configlet problem-specifications, then rerun "
            "'python3 work/R07-T042/check.py'.",
            file=sys.stderr,
        )
        return 2

    try:
        with tempfile.TemporaryDirectory(prefix="r07-t042-") as temporary:
            temp_root = Path(temporary)
            first, first_hash = generator_output(
                specs_source, temp_root / "first"
            )
            second, second_hash = generator_output(
                specs_source, temp_root / "second"
            )
            if first_hash != second_hash:
                raise RuntimeError("The two runs did not use the same canonical-data.json")
            if first != second:
                raise RuntimeError(
                    "Tournament test generation differs between clean runs "
                    "after removing only the generated timestamp."
                )
            committed = (ROOT / GENERATED_TEST).read_text(encoding="utf-8")
            committed_normalized = "".join(
                line
                for line in committed.splitlines(keepends=True)
                if not line.startswith("# generated on ")
            )
            if first != committed_normalized:
                raise RuntimeError(
                    "Committed test-tournament.bats is stale: regenerate it with "
                    "'python3 bin/test-generator --no-pull tournament'."
                )
            validate_reference(specs_source, temp_root / "validation")

        print("PASS: two clean tournament generations are identical.")
        print("PASS: only the generated timestamp was normalized.")
        print("PASS: canonical tournament data SHA-256 was identical in both runs.")
        print("PASS: the official tournament reference validation succeeded.")
        return 0
    except (OSError, RuntimeError, ValueError, KeyError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
