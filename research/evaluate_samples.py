"""Reproducible pretrained-model comparison of *all* four fixed public samples.

No training or threshold tuning. Publisher-curated same-dataset examples, not
independently verified holdout or clinical validation. Run with the pinned ONNX and
sample files from evaluation-manifest.json in a local directory.
"""
import argparse
import contextlib
import hashlib
import json
from pathlib import Path
import platform
import traceback

import nibabel as nib
import numpy as np
# Set the documented full 1DS telemetry opt-out before runtime initialization.
import os
os.environ["ORT_DISABLE_TELEMETRY"] = "1"
import onnxruntime as ort
ort.disable_telemetry_events()
from run_prediction import run, EXPECTED_SHA

BASE = Path(__file__).resolve().parent

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def metrics(pred, ref):
    if pred.shape != ref.shape:
        raise ValueError("Mask shapes differ")
    n, r = int(pred.sum()), int(ref.sum())
    i = int(np.count_nonzero(pred & ref))
    return {"predicted_voxels": n, "reference_voxels": r, "intersection_voxels": i,
            "false_positive_voxels": n-i, "false_negative_voxels": r-i,
            "dice": (2*i/(n+r)) if n+r else None}

def evaluate(inputs: Path, output: Path):
    manifest = json.loads((BASE/"evaluation-manifest.json").read_text())
    model = inputs/"segresnet.onnx"
    checks = {**manifest["sha256"], "segresnet.onnx": EXPECTED_SHA}
    for file, checksum in checks.items():
        if sha(inputs/file) != checksum:
            raise ValueError(f"Input checksum mismatch: {file}")
    assert EXPECTED_SHA == manifest["model_sha256"]
    cases = sorted(f.split(".")[0] for f in manifest["sha256"] if not f.endswith("_seg.nii.gz"))
    assert cases == ["BRATS_075", "BRATS_095", "BRATS_156", "BRATS_238"]
    output.mkdir(parents=True, exist_ok=True)
    result = {"scope": manifest["selection"], "model_sha256": EXPECTED_SHA,
              "manifest_sha256":sha(BASE/"evaluation-manifest.json"),
              "python":platform.python_version(), "numpy":np.__version__,
              "nibabel":nib.__version__, "onnxruntime":ort.__version__, "cases":[]}
    for case in cases:
        row = {"case":case}
        try:
            scan=inputs/f"{case}.nii.gz"; ref_path=inputs/f"{case}_seg.nii.gz"
            pred_path=output/f"{case}_pred.nii.gz"
            # No reference mask is read during inference.
            with (output/f"{case}.log").open("w") as log, contextlib.redirect_stdout(log):
                run(scan,model,pred_path)
            p,r,img=nib.load(pred_path),nib.load(ref_path),nib.load(scan)
            if p.shape != r.shape or p.shape != img.shape[:3] or not np.allclose(p.affine,r.affine) or not np.allclose(p.affine,img.affine):
                raise ValueError("Reference/prediction/scan geometry mismatch")
            pv,rv=np.asanyarray(p.dataobj),np.asanyarray(r.dataobj)
            if not set(np.unique(pv)).issubset({0,1}) or not set(np.unique(rv)).issubset({0,1,2,3}) or not (rv>0).any():
                raise ValueError("Unexpected label values or empty reference")
            row.update(metrics(pv>0,rv>0)); row.update(status="complete",pred_sha256=sha(pred_path),
                image_sha256=sha(scan),reference_sha256=sha(ref_path),voxel_spacing_mm=list(map(float,img.header.get_zooms()[:3])))
        except Exception as e:
            row.update(status="failed",error=f"{type(e).__name__}: {e}")
            (output/f"{case}.error.log").write_text(traceback.format_exc())
        result["cases"].append(row)
        rows=[x for x in result["cases"] if x["status"]=="complete"]
        result["complete_count"]=len(rows)
        result["expected_count"]=len(cases)
        # No pooled score until every fixed case has either completed or explicitly failed.
        result["mean_dice"]=float(np.mean([x["dice"] for x in rows])) if len(rows)==len(cases) else None
        (output/"evaluation.json").write_text(json.dumps(result,indent=2)+"\n")
        print(json.dumps(row),flush=True)
    if result["complete_count"]!=len(cases): raise SystemExit(1)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args(); evaluate(args.inputs,args.output)
