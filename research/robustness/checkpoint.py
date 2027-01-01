"""Capture an atomic results snapshot and all its already verified mask files."""
from pathlib import Path
import argparse,hashlib,json,tempfile,zipfile,shutil
from summarize import generate
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checkpoint(dest):
    snapshot_bytes=(ROOT/"out/results.json").read_bytes()
    snapshot=json.loads(snapshot_bytes)
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        tmp=Path(tmp); snap=tmp/"out";snap.mkdir(); (snap/"results.json").write_bytes(snapshot_bytes)
        for r in snapshot["jobs"]:
            if r["status"]=="complete":
                src=ROOT/"out"/r["file"]
                if sha(src)!=r["prediction_sha256"]:raise ValueError("Mask differs from snapshot")
                shutil.copyfile(src,snap/r["file"])
            else:
                f=ROOT/"out"/f"{r['case']}_{r['condition']}.error.log"
                if f.exists():shutil.copyfile(f,snap/f.name)
        generate(snap,tmp/"report")
        temporary=dest.with_suffix(".tmp")
        with zipfile.ZipFile(temporary,"w",zipfile.ZIP_DEFLATED) as z:
            for f in ["protocol.json","run_robustness.py","test_robustness.py","test_summary.py","test_orchestration.py","run_all.py","summarize.py","checkpoint.py","README.md","requirements.txt","Training-Pilot-Plan.md","training_candidates.json","select_training_candidates.py"]:z.write(ROOT/f,f)
            for rel in ["out","report"]:
                for f in (tmp/rel).iterdir():z.write(f,rel+"/"+f.name)
        temporary.replace(dest)
        print("snapshot",len(snapshot["jobs"]),"jobs, archive",dest,"sha256",sha(dest))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("destination",type=Path)
    a=p.parse_args();checkpoint(a.destination)
