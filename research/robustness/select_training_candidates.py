"""Prepare deterministic *candidate* internal train/validation/test IDs only.
Requires independently verified subject grouping before any real training.
No image data or outcomes are accessed here.
"""
from pathlib import Path
import argparse, hashlib,json
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rank(case):return hashlib.sha256(("SECTION-TRAIN-DROPOUT-V1:"+case).encode()).hexdigest()
def select(source):
    splitp=source/"audit-msd_split.json";fingerp=source/"audit-msd_fingerprints.json";planp=source/"extended-evaluation-plan.json"
    split=json.loads(splitp.read_text()); fingerprints=json.loads(fingerp.read_text())["cases"];plan=json.loads(planp.read_text())
    if sha(splitp)!="5e6e8798a31ba50e52b1cb60159eb569db8cb8db0542ec27f59518084c6681b3" or sha(fingerp)!="9cf13b8183a3d320783870431bee53e6e608a5566584aaf017786a6ca73ec019":
        raise ValueError("Unpinned publisher records")
    prior_ids=set(plan["selected_cases"])|set(plan["excluded_demo_cases"])|set(plan["excluded_known_duplicate_test_ids"])
    known_repeats={f"BRATS_{i:03}" for i in list(range(1,21))+list(range(275,295))}
    # Conservative exclusion: if ANY corresponding sequence exactly repeats in ANY published record, remove that candidate.
    groups={}
    for c,row in fingerprints.items():
        for seq,digest in row["scans"].items():groups.setdefault((seq,digest),set()).add(c)
    repeats=set().union(*(members for members in groups.values() if len(members)>1),set())
    eligible=[]
    for c in split["train"]:
        row=fingerprints[c]
        if row["split"]!="train" or set(row["scans"])!={"t2f","t1n","t1c","t2w"}:
            raise ValueError("Manifest mismatch")
        if c in prior_ids|known_repeats|repeats:continue
        eligible.append(c)
    ranked=sorted(eligible,key=rank)
    if len(ranked)<72:raise ValueError("Too few candidate IDs")
    candidate={"status":"candidate only; source patient grouping and actual scan fingerprint verification required before any training or final test lock",
               "source_split_sha256":sha(splitp),"source_fingerprint_sha256":sha(fingerp),"source_previous_evaluation_plan_sha256":sha(planp),
               "selection":"SHA-256 rank of SECTION-TRAIN-DROPOUT-V1:<ID> among publisher-declared train IDs, excluding known repeated IDs, any exact same-sequence fingerprint repeated across publisher records, previous evaluation/demo exclusions; first 48 train, next 12 validation, next 12 internal test. NO outcomes accessed. Not a claim of independent patient IDs.",
               "candidate_count":len(eligible),"candidate_train_ids":ranked[:48],"candidate_validation_ids":ranked[48:60],"candidate_internal_test_ids":ranked[60:72],
               "known_repeated_ranges_excluded":["001-020","275-294"],"exact_same_sequence_repeat_case_ids":sorted(repeats),
               "frozen_before_training":"Candidate manifest not enough to prove patient-level grouping. Verify group provenance (repeat visits/sites), original scans/labels and normalized fingerprint/duplicate audit before locking actual train/validation/test membership. Conservative removal and replacements only by next rank, documented before training, if subject linkage invalidates candidates. Never access test metrics during tuning. If provenance unavailable, label case-level only or defer locked-patient claims."}
    groupsets=[set(candidate[k]) for k in ("candidate_train_ids","candidate_validation_ids","candidate_internal_test_ids")]
    assert len(set.union(*groupsets))==72 and all(not (g&(prior_ids|known_repeats|repeats)) for g in groupsets)
    return candidate
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();a.output.write_text(json.dumps(select(a.source),indent=2)+"\n")
