#!/usr/bin/env python3
"""Verify binary-search using an isolated reference copy."""
import os
os.environ["BATS_RUN_SKIPPED"] = "true"
import hashlib, json, re, shutil, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SLUG="binary-search"
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else "MISSING"
def run_case(mode="reference", empty=False):
    exercise=ROOT/"exercises/practice"/SLUG
    cfg=json.loads((exercise/".meta/config.json").read_text())
    learner=[exercise/name for name in cfg["files"]["solution"]]
    before={str(path):sha(path) for path in learner}
    with tempfile.TemporaryDirectory(prefix="r07-t039-") as td:
        scratch=Path(td); dest=scratch/"exercises/practice"/SLUG
        shutil.copytree(exercise,dest)
        shutil.copytree(ROOT/"bin",scratch/"bin")
        shutil.copy2(ROOT/"config.json",scratch/"config.json")
        reference=(dest/cfg["files"]["example"][0]).read_text()
        if mode=="mutant":
            changed=reference.replace("target == .[$mid] then $mid","false then $mid")
            if changed==reference: raise AssertionError("Mutation did not change the reference")
            reference=changed
        for name in cfg["files"]["solution"]:(dest/name).write_text(reference)
        if empty:(dest/cfg["files"]["test"][0]).write_text('# [[ $BATS_RUN_SKIPPED == "true" ]] || skip\n')
        result=subprocess.run(["bash","bin/validate_one_exercise",f"exercises/practice/{SLUG}"],cwd=scratch,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        counts=[int(x) for x in re.findall(r"(?m)^1\.(\d+)\s*$",result.stdout)]
        count=counts[-1] if counts else len(re.findall(r"(?m)^(?:ok|not ok) \d+\b",result.stdout))
        if empty and (result.returncode==0 or count!=0): raise AssertionError("Zero-test run was not rejected")
        if mode=="mutant" and result.returncode==0: raise AssertionError("Mutant unexpectedly passed")
        if mode=="reference" and not empty and (result.returncode!=0 or count<3): raise AssertionError(f"Reference failed or too few cases: {count}\n{result.stdout}")
        output=result.stdout; exit_code=result.returncode
    after={str(path):sha(path) for path in learner}
    if before!=after: raise AssertionError("Learner solution hashes changed")
    return {"mode":mode,"empty":empty,"exit_code":exit_code,"test_count":count,"scratch_cleaned":not Path(td).exists(),"learner_hashes_unchanged":True,"output":output}
def main():
    reports=[run_case(),run_case("mutant"),run_case(empty=True)]
    evidence=ROOT/"work/R07-T039/evidence";evidence.mkdir(parents=True,exist_ok=True)
    (evidence/"report.json").write_text(json.dumps({"task":"R07-T039","checks":reports},indent=2)+"\n")
    print("PASS: reference, failing mutant, zero-test rejection, and unchanged learner files")
if __name__=="__main__":main()
