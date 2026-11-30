#!/usr/bin/env python3
import os
os.environ["BATS_RUN_SKIPPED"] = "true"
import hashlib,json,re,shutil,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; SLUG="run-length-encoding"
def run(mutant=False):
 ex=ROOT/"exercises/practice"/SLUG; cfg=json.loads((ex/".meta/config.json").read_text())
 with tempfile.TemporaryDirectory(prefix="r07-t043-") as td:
  scratch=Path(td); dest=scratch/"exercises/practice"/SLUG
  shutil.copytree(ex,dest); shutil.copytree(ROOT/"bin",scratch/"bin"); shutil.copy2(ROOT/"config.json",scratch/"config.json")
  ref=dest/cfg["files"]["example"][0]; content=ref.read_text()
  if mutant:
   changed=content.replace('if $count == "1" then "" else $count end','if $count != "1" then "" else $count end')
   if changed==content: raise AssertionError("Mutation target not found")
   content=changed
  for rel in cfg["files"]["solution"]:(dest/rel).write_text(content)
  p=subprocess.run(["bash","bin/validate_one_exercise",f"exercises/practice/{SLUG}"],cwd=scratch,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  nums=[int(x) for x in re.findall(r"(?m)^1\.(\d+)\s*$",p.stdout)]
  count=nums[-1] if nums else len(re.findall(r"(?m)^(?:ok|not ok) \d+\b",p.stdout))
  if count<3: raise AssertionError(f"Expected enabled regression cases, got {count}\n{p.stdout}")
  if (not mutant and p.returncode!=0) or (mutant and p.returncode==0):
   raise AssertionError(f"Unexpected validator exit {p.returncode} for mutant={mutant}\n{p.stdout}")
  return {"mutant":mutant,"exit_code":p.returncode,"test_count":count,"output":p.stdout}
def main():
 ex=ROOT/"exercises/practice"/SLUG; cfg=json.loads((ex/".meta/config.json").read_text())
 learner=[ex/p for p in cfg["files"]["solution"]]
 before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "MISSING" for p in learner}
 reports=[run(),run(True)]
 after={str(p):hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "MISSING" for p in learner}
 if before!=after: raise AssertionError("Learner solution changed")
 out=ROOT/"work/R07-T043/evidence";out.mkdir(parents=True,exist_ok=True)
 (out/"report.json").write_text(json.dumps({"task":"R07-T043","checks":reports,"learner_hashes_unchanged":True},indent=2)+"\n")
 print("PASS: original passes and the deliberate singleton/count mutant is rejected")
if __name__=="__main__":main()
