#!/usr/bin/env python3
"""Reproduce frozen missing-modality stress test; not clinical inference."""
from __future__ import annotations
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import platform
import time
import traceback

import nibabel as nib
import numpy as np
# Set the documented full 1DS telemetry opt-out before runtime initialization.
import os
os.environ["ORT_DISABLE_TELEMETRY"] = "1"
import onnxruntime as ort
ort.disable_telemetry_events()

ROOT = Path(__file__).resolve().parent
PROTOCOL_PATH = ROOT / "protocol.json"
PROTOCOL_SHA = "421c115196130e8a496025b291d488152b5031c078cbc25fd75e67711b22c31b"
PATCH, STRIDE = 160, 80

def sha(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()

def atomic_json(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    temp.replace(path)

def starts(n):
    if n < PATCH:
        raise ValueError("Pad before sliding windows")
    return list(range(0, n-PATCH, STRIDE)) + [n-PATCH]

def check_geometry(img, shape, affine, name):
    if img.shape != shape or not np.allclose(img.affine, affine):
        raise ValueError(f"{name} geometry mismatch")

def prepare(scan):
    """Exact original complete-input normalization and crop. No labels."""
    img = nib.load(scan)
    if img.shape != (240,240,155,4) or nib.aff2axcodes(img.affine) != ('R','A','S') or not np.allclose(img.header.get_zooms()[:3], [1,1,1], atol=1e-3):
        raise ValueError("Expected registered four-channel public research MRI")
    x = np.moveaxis(img.get_fdata(dtype=np.float32), -1, 0)
    if not np.isfinite(x).all():
        raise ValueError("MRI contains non-finite voxels")
    for c in range(4):
        v = x[c] != 0
        values = x[c][v]
        if not len(values) or values.std() <= 0:
            raise ValueError("Empty or degenerate complete-input sequence")
        x[c][v] = (values - values.mean()) / values.std()
    brain = (x != 0).any(0)
    indices = np.nonzero(brain)
    box = tuple(slice(int(i.min()), int(i.max()) + 1) for i in indices)
    cropped = x[(slice(None), *box)].copy()
    shape = cropped.shape[1:]
    pad = [(max(0, PATCH-n)//2, max(0, PATCH-n)-max(0, PATCH-n)//2) for n in shape]
    padded = np.pad(cropped, [(0,0), *pad])
    return img.affine, brain.shape, box, shape, pad, padded

def perturb(padded, condition):
    # Apply only after complete-input normalization/crop to hold all geometry and
    # normalization of available channels fixed. This is not missing-file handling.
    altered = padded.copy()
    if condition == "complete_control":
        pass
    elif condition == "no_flair_zero":
        altered[0] = 0
    elif condition == "no_t1ce_zero":
        altered[2] = 0
    elif condition == "no_flair_copy_t2":
        altered[0] = altered[3]
    else:
        raise ValueError("Undeclared condition")
    return altered

def session_for(model, required_sha):
    if sha(model) != required_sha:
        raise ValueError("Unexpected model digest")
    ort.disable_telemetry_events()
    so = ort.SessionOptions()
    so.intra_op_num_threads = 1
    so.inter_op_num_threads = 1
    so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    session = ort.InferenceSession(str(model), sess_options=so, providers=["CPUExecutionProvider"])
    inp = session.get_inputs()[0]
    if inp.name != "scans" or inp.shape != [1,4,160,160,160]:
        raise ValueError("Unexpected model input")
    return session

def infer(session, prepared, condition):
    affine, full_shape, box, shape, pad, padded = prepared
    altered = perturb(padded, condition)
    sums = np.zeros(altered.shape[1:], dtype=np.float32)
    counts = np.zeros_like(sums, dtype=np.uint8)
    windows = list(itertools.product(*(starts(n) for n in altered.shape[1:])))
    t0 = time.monotonic()
    for idx, offsets in enumerate(windows, 1):
        slices = tuple(slice(s, s+PATCH) for s in offsets)
        patch = np.ascontiguousarray(altered[(slice(None), *slices)][None], dtype=np.float32)
        logits = session.run(["logits"], {"scans":patch})[0]
        if logits.shape != (1,3,PATCH,PATCH,PATCH) or not np.isfinite(logits).all():
            raise ValueError("Unexpected model output")
        sums[slices] += logits[0,0]
        counts[slices] += 1
        print(condition, "window", idx, "/", len(windows), "elapsed_s", round(time.monotonic()-t0,1), flush=True)
    if (counts == 0).any():
        raise AssertionError("Inference missed voxels")
    unpad = tuple(slice(a, a+n) for (a,_),n in zip(pad,shape))
    mask = np.zeros(full_shape, dtype=np.uint8)
    mask[box] = (sums[unpad] > 0)
    return mask, {"inference_seconds":round(time.monotonic()-t0, 2), "windows":len(windows), "crop_shape": list(shape), "crop_bounds":[[s.start,s.stop] for s in box], "padding":pad}

def measures(pred, ref):
    if pred.shape != ref.shape:
        raise ValueError("Mask shapes differ")
    n, r = int(pred.sum()), int(ref.sum())
    i = int(np.count_nonzero(pred & ref))
    return {
        "predicted_voxels":n, "reference_voxels":r, "intersection_voxels":i,
        "false_positive_voxels":n-i, "false_negative_voxels":r-i,
        "dice":float(2*i/(n+r)) if n+r else None, "precision":float(i/n) if n else None,
        "voxel_recall":float(i/r) if r else None, "prediction_reference_volume_ratio":float(n/r) if r else None,
    }

def verify_inputs(source, case, row):
    img=source/"extended-input"/f"{case}.nii.gz"
    label=source/"extended-input"/f"{case}_seg.nii.gz"
    baseline=source/"extended-output"/f"{case}_pred.nii.gz"
    actual = {"image_sha256":sha(img), "reference_sha256":sha(label), "pred_sha256":sha(baseline)}
    for k,v in actual.items():
        if row[k]!=v:
            raise ValueError(f"Source {case} {k} mismatch")
    if row["status"]!="complete" or not row["canonical_4_channel_fingerprints_match"] or not row["no_exact_same_sequence_fingerprints_train_val"]:
        raise ValueError("Parent source audit missing")
    return img,label,baseline

def save_prediction(mask, affine, dest):
    result = nib.Nifti1Image(mask, affine)
    result.set_data_dtype(np.uint8)
    nib.save(result,dest)
    reread=nib.load(dest)
    check_geometry(reread,mask.shape,affine,"output")
    if not np.array_equal(np.asanyarray(reread.dataobj),mask):
        raise ValueError("Saved mask changed")

def validate_resume(row, out):
    if row["status"] == "complete":
        dest = out / row["file"]
        if sha(dest) != row["prediction_sha256"]:
            raise ValueError(f"Checkpoint output changed: {row['file']}")

def run(source, model, out, skip_optional, only_case=None, only_condition=None):
    if sha(PROTOCOL_PATH) != PROTOCOL_SHA:
        raise ValueError("Locked protocol changed")
    protocol=json.loads(PROTOCOL_PATH.read_text())
    plan_path=source/"extended-evaluation-plan.json"
    results_path=source/"extended-output"/"extended-evaluation.json"
    if sha(plan_path)!=protocol["source_plan_sha256"] or sha(results_path)!=protocol["source_evaluation_sha256"]:
        raise ValueError("Parent manifest/results changed")
    prior=json.loads(results_path.read_text())
    if prior["model_sha256"]!=protocol["model_sha256"] or prior["complete_count"]!=56:
        raise ValueError("Unexpected parent evaluation")
    cohort=protocol["cohort"]
    if cohort!=json.loads(plan_path.read_text())["initial_12_case_ids"] or len(set(cohort))!=12:
        raise ValueError("Unexpected cohort")
    lookup={r["case"]:r for r in prior["cases"]}
    if (only_case is None) != (only_condition is None):
        raise ValueError("Case and condition must be supplied together")
    if only_case is not None:
        if only_case not in cohort:
            raise ValueError("Case not in locked cohort")
        allowed=protocol["primary_conditions"]+([protocol["exploratory_condition"]] if only_case in protocol["exploratory_cases"] else [])+(["complete_control"] if only_case==cohort[0] else [])
        if only_condition not in allowed:
            raise ValueError("Condition not allowed for this locked case")
    records={case:verify_inputs(source,case,lookup[case]) for case in ([only_case] if only_case is not None else cohort)}
    out.mkdir(parents=True, exist_ok=True)
    path=out/"results.json"
    result=json.loads(path.read_text()) if path.exists() else {"protocol_sha256":PROTOCOL_SHA,
        "model_sha256":protocol["model_sha256"],"source_plan_sha256":protocol["source_plan_sha256"],
        "source_evaluation_sha256":protocol["source_evaluation_sha256"],"python":platform.python_version(),
        "numpy":np.__version__,"nibabel":nib.__version__,"onnxruntime":ort.__version__,"threads":1,"jobs":[]}
    if result["protocol_sha256"]!=PROTOCOL_SHA or result["model_sha256"]!=protocol["model_sha256"]:
        raise ValueError("Checkpoint identity mismatch")
    for row in result["jobs"]:
        validate_resume(row,out)
    session=None
    def find(case,condition):
        return next((r for r in result["jobs"] if (r["case"],r["condition"])==(case,condition)),None)
    def job(case,condition,prepared):
        nonlocal session
        previous=find(case,condition)
        if previous and previous["status"]=="complete":
            return previous
        if session is None:
            session=session_for(model,protocol["model_sha256"])
        img,label,baseline=records[case]
        row={"case":case,"condition":condition,"baseline_dice":lookup[case]["dice"]}
        dest=out/f"{case}_{condition}.nii.gz"
        try:
            # No annotation/reference or cached prediction voxel access until inference finishes.
            mask, timing = infer(session,prepared,condition)
            affine, shape=prepared[:2]
            save_prediction(mask,affine,dest)
            gt=nib.load(label); base=nib.load(baseline)
            check_geometry(gt,shape,affine,"reference")
            check_geometry(base,shape,affine,"baseline")
            gv,bv=np.asarray(gt.dataobj),np.asarray(base.dataobj)
            if not set(np.unique(gv))<={0,1,2,3} or not (gv>0).any() or not set(np.unique(bv))<={0,1}:
                raise ValueError("Reference or baseline label mismatch")
            observed=measures(bv>0,gv>0)
            if observed["dice"]!=lookup[case]["dice"]:
                raise ValueError("Cached baseline score disagrees with mask")
            m=measures(mask>0,gv>0)
            row.update(m,**timing,prediction_sha256=sha(dest),file=dest.name,
                       dice_delta=float(m["dice"]-row["baseline_dice"]),
                       agreement_dice_with_baseline=measures(mask>0,bv>0)["dice"],
                       exact_baseline_voxel_match=bool(np.array_equal(mask,bv)),
                       status="complete")
            if condition=="complete_control" and not row["exact_baseline_voxel_match"]:
                raise ValueError("Complete-input control did not reproduce baseline")
        except Exception as e:
            row.update(status="failed",error=f"{type(e).__name__}: {e}")
            (out/f"{case}_{condition}.error.log").write_text(traceback.format_exc())
        result["jobs"]=[r for r in result["jobs"] if (r["case"],r["condition"])!=(case,condition)]+[row]
        atomic_json(path,result)
        print(json.dumps(row,allow_nan=False),flush=True)
        return row
    first=cohort[0]
    control=find(first,"complete_control")
    if only_case is not None:
        prior_job=find(only_case,only_condition)
        if only_condition!="complete_control" and not (control and control["status"]=="complete" and control["exact_baseline_voxel_match"]):
            raise RuntimeError("Complete-input control must pass first")
        if prior_job and prior_job["status"]=="complete":
            print("Already verified",only_case,only_condition,flush=True)
            return
        row=job(only_case,only_condition,prepare(records[only_case][0]))
        if row["status"]!="complete":
            raise SystemExit(1)
        return
    if not control or control["status"]!="complete":
        control=job(first,"complete_control",prepare(records[first][0]))
    if control["status"]!="complete" or not control["exact_baseline_voxel_match"]:
        raise RuntimeError("Failed complete-input control; stop before primary ablations")
    for case in cohort:
        pending=[c for c in protocol["primary_conditions"] if not (find(case,c) and find(case,c)["status"]=="complete")]
        if not pending: continue
        prepared=prepare(records[case][0])
        for condition in pending:
            job(case,condition,prepared)
        del prepared
    if not skip_optional:
        condition=protocol["exploratory_condition"]
        for case in protocol["exploratory_cases"]:
            if not (find(case,condition) and find(case,condition)["status"]=="complete"):
                job(case,condition,prepare(records[case][0]))
    all_primary=all(find(case,c) and find(case,c)["status"]=="complete" for case in cohort for c in protocol["primary_conditions"])
    if not all_primary:
        raise SystemExit(1)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path,help="Extracted parent full-evaluation evidence + original input pairs")
    p.add_argument("model",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--skip-optional",action="store_true")
    p.add_argument("--case",help="Run one locked case-condition then release model memory on exit")
    p.add_argument("--condition",help="Run one locked case-condition then release model memory on exit")
    a=p.parse_args()
    run(a.source,a.model,a.out,a.skip_optional,a.case,a.condition)
