"""Quick offline consistency check for committed research evidence.

No dependencies, raw MRI downloads, model weights or inference. This verifies
published content and arithmetic against the saved protocol and source-digest
records; it cannot establish historical subject identity or reproduce inference.
"""
import argparse
import base64
import csv
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import re
import statistics
import zipfile


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-12)


def unique_index(rows, key, expected):
    mapping = {key(row): row for row in rows}
    require(len(mapping) == len(rows) and set(mapping) == set(expected), "Duplicate, missing or unexpected case/condition")
    return mapping


def validate_counts(rec):
    pred, ref, overlap = [rec[k] for k in ("predicted_voxels", "reference_voxels", "intersection_voxels")]
    require(all(type(v) is int and v >= 0 for v in (pred, ref, overlap)) and ref > 0 and overlap <= min(pred, ref), "Invalid voxel counts")
    require(rec["false_positive_voxels"] == pred - overlap and rec["false_negative_voxels"] == ref - overlap, "Inconsistent error voxel counts")
    require(close(rec["dice"], 2 * overlap / (pred + ref)), "Inconsistent Dice from voxel counts")


def validate_reference_evidence(root):
    research = root / "research"
    plan_path = research / "extended-evaluation-plan.json"
    plan = load(plan_path)
    split = load(research / "audit-msd_split.json")
    expected = set(split["test"]) - set(plan["excluded_demo_cases"]) - set(plan["excluded_known_duplicate_test_ids"])
    require(len(expected) == 56 and set(plan["selected_cases"]) == expected and len(plan["selected_cases"]) == 56, "Evaluation selection mismatch")
    require(not (expected & (set(split["train"]) | set(split["val"]))), "Case ID leakage across declared publisher split")
    eval_path = research / "extended-output" / "extended-evaluation.json"
    evaluation = load(eval_path)
    model = load(root / "evaluation-manifest.json")["model_sha256"]
    require(evaluation["model_sha256"] == model and evaluation["plan_sha256"] == sha(plan_path.read_bytes()), "Baseline model or plan mismatch")
    require(evaluation["archive_etag"] == plan["official_archive_etag"], "Source archive ETag mismatch")
    source = load(research / "extended-input" / "official-case-digests.json")
    complete = unique_index(evaluation["cases"], lambda row: row["case"], expected)
    require(evaluation["expected_count"] == evaluation["complete_count"] == len(expected), "Incomplete baseline run")
    for case,row in complete.items():
        require(row["status"] == "complete" and row["canonical_4_channel_fingerprints_match"] and row["no_exact_same_sequence_fingerprints_train_val"], "Unverified baseline case")
        require(row["image_sha256"] == source[f"{case}.nii.gz"] and row["reference_sha256"] == source[f"{case}_seg.nii.gz"], "Source digest mismatch")
        validate_counts(row)
    require(close(statistics.mean(row["dice"] for row in complete.values()), evaluation["mean_dice"]), "Baseline mean mismatch")

    robust = research / "robustness"
    protocol_path = robust / "protocol.json"
    protocol = load(protocol_path)
    result = load(robust / "results.json")
    require(result["protocol_sha256"] == sha(protocol_path.read_bytes()) and result["source_evaluation_sha256"] == sha(eval_path.read_bytes()), "Robustness provenance mismatch")
    require(result["model_sha256"] == protocol["model_sha256"] == model and result["source_plan_sha256"] == protocol["source_plan_sha256"] == evaluation["plan_sha256"], "Robustness model/plan mismatch")
    cohort = protocol["cohort"]
    require(cohort == plan["initial_12_case_ids"] and len(set(cohort)) == 12, "Paired cohort mismatch")
    require(protocol["primary_conditions"] == ["no_flair_zero", "no_t1ce_zero"], "Primary condition mismatch")
    expected_jobs = {(case,cond) for case in cohort for cond in protocol["primary_conditions"]}
    expected_jobs.update((case,protocol["exploratory_condition"]) for case in protocol["exploratory_cases"])
    expected_jobs.add((cohort[0],"complete_control"))
    require(len(expected_jobs) == 29, "Unexpected experiment design")
    jobs = unique_index(result["jobs"],lambda r:(r["case"],r["condition"]),expected_jobs)
    with zipfile.ZipFile(robust / "evidence.zip") as z:
        require(z.testzip() is None, "Corrupt robustness archive")
        require(json.loads(z.read("out/results.json")) == result, "Archive results mismatch")
        for (case,cond),row in jobs.items():
            require(row["status"] == "complete" and close(row["baseline_dice"], complete[case]["dice"]), "Incomplete or mismatched paired case")
            require(close(row["dice_delta"], row["dice"] - complete[case]["dice"]), "Paired difference mismatch")
            validate_counts(row)
            require(row["file"] == f"{case}_{cond}.nii.gz" and sha(z.read("out/" + row["file"])) == row["prediction_sha256"], "Archived prediction digest mismatch")
    control = jobs[cohort[0],"complete_control"]
    require(control["exact_baseline_voxel_match"] and control["prediction_sha256"] == complete[cohort[0]]["pred_sha256"], "Control differs from baseline")
    summary = load(robust / "summary.json")
    for cond in protocol["primary_conditions"]:
        selected = [jobs[case,cond] for case in cohort]
        require(summary[cond]["n"] == len(selected) and summary["primary_completion"][cond] == len(selected), "Primary summary count mismatch")
        require(close(summary[cond]["mean_dice"],statistics.mean(x["dice"] for x in selected)) and close(summary[cond]["mean_delta"],statistics.mean(x["dice_delta"] for x in selected)), "Primary summary mean mismatch")
    require(summary["primary_complete_control"] and summary["failures"] == [], "Non-complete experiment")
    print("56 complete-input results; 29 paired/control jobs, source digests and summary arithmetic verified.")
    return complete, jobs, cohort


def script_text(html, key):
    parts = re.findall(r'<script id="'+re.escape(key)+r'"[^>]*>([^<]*)</script>',html)
    require(len(parts)==1,f"Missing/duplicate script data: {key}")
    return parts[0]


def validate_gallery(root, name, expected, layers, scores=None):
    html = (root / name).read_text()
    require(json.loads(script_text(html,"catalog")) == expected, "Gallery study selection mismatch")
    for i,case in enumerate(expected):
        meta = json.loads(script_text(html,f"meta-{i}"))
        dims = meta["dims"]
        require(meta["case"] == case and len(dims)==3 and all(type(x) is int and 2<=x<=512 for x in dims),"Gallery metadata invalid")
        n = math.prod(dims)
        require(n*layers <= 140_000_000,"Gallery payload too large")
        compressed = base64.b64decode(script_text(html,f"payload-{i}"),validate=True)
        with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as gz:
            raw = gz.read(n*layers+1)
        require(len(raw)==n*layers and sha(raw)==meta["sha256"],"Gallery payload length or digest mismatch")
        mask_counts=[]
        for k in range(4,layers):
            a=raw[n*k:n*(k+1)]
            count=a.count(1)
            require(a.count(0)+count==n,"Non-binary mask payload")
            mask_counts.append(count)
        ref=raw[4*n:5*n]
        if scores:
            recs=scores[case]
            require(meta["maskVoxelCounts"]==mask_counts and meta["scores"]==[r["dice"] for r in recs],"Comparison metadata mismatch")
            for k,rec in enumerate(recs,start=5):
                pred=raw[k*n:(k+1)*n]
                require(mask_counts[0]==rec["reference_voxels"] and mask_counts[k-4]==rec["predicted_voxels"], "Comparison mask counts mismatch")
                tp=sum(a&b for a,b in zip(ref,pred))
                require(tp==rec["intersection_voxels"],"Comparison overlap mismatch")
        else:
            p=meta["prediction"]
            require(mask_counts==[p["referenceVoxelCount"],p["predictionVoxelCount"]],"Gallery mask counts mismatch")
            tp=sum(a&b for a,b in zip(ref,raw[5*n:6*n]))
            require(close(p["caseDice"],2*tp/sum(mask_counts)),"Gallery Dice mismatch")
    print(f"{name}: {len(expected)} embedded study payloads, masks and Dice verified.")


def validate_surface(root, complete, jobs, cohort):
    with (root/"research/robustness/surface_metrics.csv").open(newline="") as f:
        rows=list(csv.DictReader(f))
    expected={(case,cond) for case in cohort for cond in ("complete","no_flair_zero","no_t1ce_zero")}
    mapping=unique_index(rows,lambda r:(r["case"],r["condition"]),expected)
    for (case,cond),row in mapping.items():
        source=complete[case] if cond=="complete" else jobs[case,cond]
        digest=source["pred_sha256"] if cond=="complete" else source["prediction_sha256"]
        require(row["prediction_sha256"]==digest and close(float(row["dice"]),source["dice"]),"Surface row source mismatch")
        require(row["status"]=="complete" and all(math.isfinite(float(row[k])) and float(row[k])>=0 for k in ("hd95_mm","assd_mm")),"Invalid surface distance")
    print("36 exploratory surface-metric rows verified against source prediction digests.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parent.parent)
    a=parser.parse_args()
    complete,jobs,cohort=validate_reference_evidence(a.root)
    validate_gallery(a.root,"Section-MRI-Gallery.html",["BRATS_075","BRATS_095","BRATS_156","BRATS_238"],6)
    ordered=sorted(cohort,key=lambda c:(jobs[c,"no_flair_zero"]["dice_delta"],c))
    selected=[ordered[0],ordered[len(ordered)//2],ordered[-1]]
    validate_gallery(a.root,"Section-MRI-Robustness.html",selected,8,{c:[complete[c],jobs[c,"no_flair_zero"],jobs[c,"no_t1ce_zero"]] for c in selected})
    validate_surface(a.root,complete,jobs,cohort)
    print("Archive consistency passed. This does not reproduce inference or independently validate clinical performance.")


if __name__=="__main__":
    main()
