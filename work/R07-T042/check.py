#!/usr/bin/env python3
import os
os.environ["BATS_RUN_SKIPPED"] = "true"
import hashlib,json,re,shutil,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; SLUG="tournament"
def normalized(path):
 return re.sub(r"(?m)^# generated on .*\n","",path.read_text())
def main():
 specs=Path.home()/".cache/exercism/configlet/problem-specifications"
 canonical=specs/"exercises/tournament/canonical-data.json"
 if not canonical.is_file(): raise SystemExit(f"Missing canonical specs: {canonical}. Install/update configlet problem-specifications first.")
 outputs=[]
 for _ in range(2):
  with tempfile.TemporaryDirectory(prefix="r07-t042-") as td:
   scratch=Path(td)
   shutil.copytree(ROOT/"exercises",scratch/"exercises")
   shutil.copytree(ROOT/"bin",scratch/"bin")
   shutil.copy2(ROOT/"config.json",scratch/"config.json")
   (scratch/"specs").mkdir()
   shutil.copytree(specs/"exercises",scratch/"specs/exercises")
   env=__import__("os").environ.copy();env["HOME"]=str(Path.home())
   p=subprocess.run(["python3","bin/test-generator","--no-pull",SLUG],cwd=scratch,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
   if p.returncode: raise AssertionError(f"Generator failed: {p.stdout}")
   outputs.append(normalized(scratch/"exercises/practice/tournament/test-tournament.bats"))
 if outputs[0]!=outputs[1]: raise AssertionError("Two fresh generations differ beyond generated timestamp")
 # Run the focused exercise validator against the maintained reference in a third scratch copy.
 with tempfile.TemporaryDirectory(prefix="r07-t042-validate-") as td:
  scratch=Path(td); ex=ROOT/"exercises/practice"/SLUG; dest=scratch/"exercises/practice"/SLUG
  shutil.copytree(ex,dest);shutil.copytree(ROOT/"bin",scratch/"bin");shutil.copy2(ROOT/"config.json",scratch/"config.json")
  cfg=json.loads((dest/".meta/config.json").read_text());ref=(dest/cfg["files"]["example"][0]).read_text()
  for rel in cfg["files"]["solution"]:(dest/rel).write_text(ref)
  p=subprocess.run(["bash","bin/validate_one_exercise",f"exercises/practice/{SLUG}"],cwd=scratch,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  if p.returncode: raise AssertionError(p.stdout)
 out=ROOT/"work/R07-T042/evidence";out.mkdir(parents=True,exist_ok=True)
 (out/"report.json").write_text(json.dumps({"task":"R07-T042","reproducible":True,"timestamp_normalized":True,"validation_exit_code":p.returncode},indent=2)+"\n")
 print("PASS: two tournament generations match and the reference validates")
if __name__=="__main__":main()
