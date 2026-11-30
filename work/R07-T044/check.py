#!/usr/bin/env python3
import os
os.environ["BATS_RUN_SKIPPED"] = "true"
import hashlib, json, re, shutil, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SLUG="rotational-cipher"
def main():
    ex=ROOT/"exercises/practice"/SLUG
    cfg=json.loads((ex/".meta/config.json").read_text())
    learner=[ex/p for p in cfg["files"]["solution"]]
    before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "MISSING" for p in learner}
    with tempfile.TemporaryDirectory(prefix="r07-t044-") as td:
        scratch=Path(td); dest=scratch/"exercises/practice"/SLUG
        shutil.copytree(ex,dest); shutil.copytree(ROOT/"bin",scratch/"bin"); shutil.copy2(ROOT/"config.json",scratch/"config.json")
        reference=(dest/cfg["files"]["example"][0]).read_text()
        for rel in cfg["files"]["solution"]:(dest/rel).write_text(reference)
        p=subprocess.run(["bash","bin/validate_one_exercise",f"exercises/practice/{SLUG}"],cwd=scratch,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        counts=[int(x) for x in re.findall(r"(?m)^1\.(\d+)\s*$",p.stdout)]
        count=counts[-1] if counts else len(re.findall(r"(?m)^(?:ok|not ok) \d+\b",p.stdout))
        if p.returncode or count<3: raise AssertionError(f"Reference failed or named cases absent; count={count}\n{p.stdout}")
    after={str(p):hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "MISSING" for p in learner}
    if before!=after: raise AssertionError("Learner starter files changed")
    out=ROOT/"work/R07-T044/evidence"; out.mkdir(parents=True,exist_ok=True)
    (out/"report.json").write_text(json.dumps({"task":"R07-T044","exit_code":p.returncode,"test_count":count,"learner_hashes_unchanged":True},indent=2)+"\n")
    print(f"PASS: rotational-cipher reference; {count} tests")
if __name__=="__main__": main()
