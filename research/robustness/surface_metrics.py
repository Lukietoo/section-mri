"""Post-hoc secondary analysis of locked, already-computed masks.

HD95 = max of the two directed 95th percentiles of Euclidean distances
between foreground boundary voxel centers, using six-connected erosion.
ASSD = pooled mean of the two directed sets of distances. All distances
are in physical mm. Empty masks are undefined, never dropped silently.
This is an explicitly specified research metric, not a clinical endpoint
or a claim of exact parity with a challenge's evaluator.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import nibabel as nib
import numpy as np
from scipy.ndimage import binary_erosion, distance_transform_edt, generate_binary_structure

HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def surface_metrics(a, b, spacing):
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    spacing = tuple(float(x) for x in spacing)
    if a.ndim != 3 or a.shape != b.shape or len(spacing) != 3 or not all(np.isfinite(x) and x > 0 for x in spacing):
        raise ValueError("Invalid spatial grid")
    if not a.any() or not b.any():
        return None, None
    # Cropping to union + one background voxel per side changes neither
    # the boundary samples nor mutual distances; pad beyond image edge.
    pts = np.argwhere(a | b)
    lo = np.maximum(0, pts.min(axis=0) - 1)
    hi = np.minimum(a.shape, pts.max(axis=0) + 2)
    roi = tuple(slice(int(x), int(y)) for x, y in zip(lo, hi))
    a, b = a[roi], b[roi]
    structure = generate_binary_structure(3, 1)
    sa = a & ~binary_erosion(a, structure=structure, border_value=0)
    sb = b & ~binary_erosion(b, structure=structure, border_value=0)
    ab = distance_transform_edt(~sb, sampling=spacing)[sa]
    ba = distance_transform_edt(~sa, sampling=spacing)[sb]
    return float(max(np.percentile(ab, 95), np.percentile(ba, 95))), float((ab.sum()+ba.sum())/(ab.size+ba.size))


def load(path, expected):
    if sha(path) != expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return nib.as_closest_canonical(nib.load(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("perturbations", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    robust = json.loads((HERE / "results.json").read_text())
    protocol = json.loads((HERE / "protocol.json").read_text())
    complete_file = HERE.parent / "extended-output" / "extended-evaluation.json"
    if robust["source_evaluation_sha256"] != sha(complete_file) or robust["protocol_sha256"] != sha(HERE / "protocol.json"):
        raise ValueError("Locked source digest mismatch")
    complete = {r["case"]: r for r in json.loads(complete_file.read_text())["cases"]}
    jobs = {(r["case"], r["condition"]): r for r in robust["jobs"] if r["status"] == "complete"}
    rows = []
    for case in protocol["cohort"]:
        record = complete[case]
        ref = load(args.images / f"{case}_seg.nii.gz", record["reference_sha256"])
        labels = np.asarray(ref.dataobj)
        if not set(np.unique(labels)) <= {0, 1, 2, 3}:
            raise ValueError("Unexpected reference labels")
        reference = labels > 0
        inputs = [("complete", record, args.baseline / f"{case}_pred.nii.gz", record["pred_sha256"])]
        for cond in protocol["primary_conditions"]:
            j = jobs[case, cond]
            inputs.append((cond, j, args.perturbations / j["file"], j["prediction_sha256"]))
        for cond, rec, path, digest in inputs:
            pred = load(path, digest)
            if pred.shape != ref.shape or not np.allclose(pred.affine, ref.affine):
                raise ValueError("Mismatched mask grid")
            raw = np.asarray(pred.dataobj)
            if not set(np.unique(raw)) <= {0, 1}:
                raise ValueError("Non-binary prediction")
            mask = raw > 0
            pc, rc, tp = int(mask.sum()), int(reference.sum()), int((mask & reference).sum())
            if (pc, rc, tp) != tuple(rec[k] for k in ("predicted_voxels", "reference_voxels", "intersection_voxels")):
                raise ValueError("Mask counts disagree with original evidence")
            dice = 2 * tp / (pc + rc)
            if abs(dice - rec["dice"]) > 1e-12:
                raise ValueError("Mask Dice disagrees with original evidence")
            hd95, assd = surface_metrics(mask, reference, ref.header.get_zooms()[:3])
            rows.append({"case":case,"condition":cond,"dice":dice,"hd95_mm":hd95,"assd_mm":assd,"status":"complete" if hd95 is not None else "undefined_empty_mask","reference_voxels":rc,"prediction_voxels":pc,"prediction_sha256":digest})
            print(case,cond,f"Dice {dice:.4f}",f"HD95 {hd95:.3f}" if hd95 is not None else "HD95 undefined",flush=True)
    if len(rows)!=36:
        raise ValueError("Expected 36 fixed observations")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print("Verified 36 mask counts and Dice values against saved results",flush=True)


if __name__=="__main__":
    main()
