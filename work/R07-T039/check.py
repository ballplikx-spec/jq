#!/usr/bin/env python3
"""Verify binary-search against its maintained reference without touching learner files."""
from __future__ import annotations
import hashlib, json, re, shutil, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SLUG = "binary-search"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else "MISSING"

def run_case(reference_mode="real", empty=False):
    exercise = ROOT / "exercises/practice" / SLUG
    cfg = json.loads((exercise / ".meta/config.json").read_text())
    learner = [exercise / p for p in cfg["files"]["solution"]]
    before = {str(p): digest(p) for p in learner}
    with tempfile.TemporaryDirectory(prefix="r07-t039-") as td:
        scratch = Path(td)
        dest = scratch / "exercises/practice" / SLUG
        shutil.copytree(exercise, dest)
        shutil.copytree(ROOT / "bin", scratch / "bin")
        shutil.copy2(ROOT / "config.json", scratch / "config.json")
        ref = dest / cfg["files"]["example"][0]
        source = ref.read_text()
        if reference_mode == "mutant":
            changed = source.replace("target == .[$mid] then $mid", "false then $mid")
            if changed == source:
                raise AssertionError("Could not apply the intended binary-search mutant")
            source = changed
        for relative in cfg["files"]["solution"]:
            (dest / relative).write_text(source)
        if empty:
            (dest / cfg["files"]["test"][0]).write_text('# [[ $BATS_RUN_SKIPPED == "true" ]] || skip\n')
        p = subprocess.run(["bash", "bin/validate_one_exercise", f"exercises/practice/{SLUG}"],
                           cwd=scratch, text=True, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT)
        counts = [int(x) for x in re.findall(r"(?m)^1\\.(\\d+)\\s*$", p.stdout)]
        count = counts[-1] if counts else len(re.findall(r"(?m)^(?:ok|not ok) \\d+\\b", p.stdout))
        if empty:
            if p.returncode == 0 or count != 0:
                raise AssertionError(f"Empty selection should fail with zero tests; exit={p.returncode}, count={count}\n{p.stdout}")
        elif reference_mode == "mutant":
            if p.returncode == 0:
                raise AssertionError("Mutated reference unexpectedly passed")
        else:
            if p.returncode != 0 or count < 3:
                raise AssertionError(f"Reference validation failed or too few cases ({count})\n{p.stdout}")
        return {"mode": reference_mode, "empty": empty, "exit_code": p.returncode,
                "test_count": count, "output": p.stdout, "scratch_cleaned": not scratch.exists()}
    after = {str(p): digest(p) for p in learner}
    if before != after:
        raise AssertionError("Learner solution files changed during isolated validation")

def main():
    reports = [run_case(), run_case("mutant"), run_case(empty=True)]
    out = ROOT / "work/R07-T039/evidence"
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps({"task":"R07-T039","checks":reports}, indent=2)+"\n")
    print("PASS: binary-search reference isolation, mutation failure, and zero-test failure")
if __name__ == "__main__":
    main()
