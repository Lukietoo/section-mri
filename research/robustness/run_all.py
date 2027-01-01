#!/usr/bin/env python3
"""Memory-bounded orchestration; one fresh process per frozen case-condition."""
import argparse,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def planned_jobs(p,skip_optional=False):
    cases=p["cohort"]
    jobs=[(cases[0],"complete_control")]
    jobs.extend((case,condition) for case in cases for condition in p["primary_conditions"])
    if not skip_optional:
        jobs.extend((case,p["exploratory_condition"]) for case in p["exploratory_cases"])
    return jobs
def run(source,model,out,skip_optional=False,limit=None):
    protocol=json.loads((ROOT/"protocol.json").read_text())
    jobs=planned_jobs(protocol,skip_optional)
    done=0
    for case,condition in jobs:
        path=out/"results.json"
        existing=json.loads(path.read_text())["jobs"] if path.exists() else []
        completed=any(r["case"]==case and r["condition"]==condition and r["status"]=="complete" for r in existing)
        # Calling runner for already completed jobs verifies identities and raw mask bytes without ONNX session.
        args=[sys.executable,str(ROOT/"run_robustness.py"),str(source),str(model),str(out),"--case",case,"--condition",condition]
        print("Checking" if completed else "Running",case,condition,flush=True)
        ret=subprocess.run(args,check=False)
        if ret.returncode!=0:
            print("Stopped safely after process exit",ret.returncode,case,condition,flush=True)
            raise SystemExit(ret.returncode if ret.returncode>0 else 128-ret.returncode)
        if not completed:
            done+=1
            if limit is not None and done>=limit:
                print("Completed scheduled batch of",done,flush=True);return
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("model",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--skip-optional",action="store_true");p.add_argument("--limit",type=int,help="Stop after this many NEW verified jobs")
    a=p.parse_args();run(a.source,a.model,a.out,a.skip_optional,a.limit)
