"""Build the illustrative, offline comparison from verified original MRI and recorded masks."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import nibabel as nib
import numpy as np

HERE = Path(__file__).resolve().parent
ROBUST = HERE.parent
RESEARCH = ROBUST.parent
CONDITIONS = ("no_flair_zero", "no_t1ce_zero")
MODALITIES = ["FLAIR", "T1", "T1 + contrast", "T2"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified_volume(path, expected):
    if sha(path) != expected:
        raise ValueError(f"SHA-256 mismatch: {path.name}")
    return nib.as_closest_canonical(nib.load(path))


def verify_counts(mask, reference, record):
    p, r, tp = int(mask.sum()), int(reference.sum()), int((mask & reference).sum())
    if (p, r, tp) != tuple(record[k] for k in ("predicted_voxels", "reference_voxels", "intersection_voxels")):
        raise ValueError("Recorded segmentation voxel counts disagree")
    if abs(2 * tp / (p + r) - record["dice"]) > 1e-12:
        raise ValueError("Recorded segmentation Dice disagrees")


def pack(case, image_dir, baseline_dir, perturbation_dir, baseline, jobs):
    image_path, ref_path = image_dir / f"{case}.nii.gz", image_dir / f"{case}_seg.nii.gz"
    original = verified_volume(image_path, baseline["image_sha256"])
    ref = verified_volume(ref_path, baseline["reference_sha256"])
    preds = [verified_volume(baseline_dir / f"{case}_pred.nii.gz", baseline["pred_sha256"])]
    records = [baseline]
    for condition in CONDITIONS:
        record = jobs[case, condition]
        preds.append(verified_volume(perturbation_dir / record["file"], record["prediction_sha256"]))
        records.append(record)
    if original.shape != (240, 240, 155, 4) or nib.aff2axcodes(original.affine) != ("R", "A", "S"):
        raise ValueError(f"Unexpected image shape or orientation: {case}")
    for vol in [ref, *preds]:
        if vol.shape != original.shape[:3] or not np.allclose(vol.affine, original.affine):
            raise ValueError(f"Mismatched spatial grid: {case}")
    img = original.get_fdata(dtype=np.float32)
    if not np.isfinite(img).all() or (img < 0).any():
        raise ValueError("Unexpected image intensity")
    ref_array = np.asarray(ref.dataobj)
    pred_arrays = [np.asarray(p.dataobj) for p in preds]
    if not set(np.unique(ref_array)) <= {0, 1, 2, 3} or any(not set(np.unique(p)) <= {0, 1} for p in pred_arrays):
        raise ValueError("Invalid label values")
    reference = ref_array > 0
    masks = [p > 0 for p in pred_arrays]
    for mask, record in zip(masks, records):
        verify_counts(mask, reference, record)
    support = np.argwhere(np.any(img != 0, axis=3) | reference | np.logical_or.reduce(masks))
    low = np.maximum(0, support.min(axis=0) - 6)
    high = np.minimum(reference.shape, support.max(axis=0) + 7)
    crop = tuple(slice(int(a), int(b)) for a, b in zip(low, high))
    layers = []
    for s in range(4):
        x = img[crop + (s,)]
        vmax = np.percentile(x[x > 0], 99.5)
        layers.append(np.rint(np.clip(x / vmax, 0, 1) * 255).astype(np.uint8))
    layers.extend(x[crop].astype(np.uint8) for x in (reference, *masks))
    for layer, full in zip(layers[4:], (reference, *masks)):
        if int(layer.sum()) != int(full.sum()):
            raise ValueError("Crop hides a segmentation voxel")
    points = np.argwhere(layers[5])
    focus = points[np.argmin(np.sum((points - points.mean(axis=0)) ** 2, axis=1))] if len(points) else np.array(layers[5].shape) // 2
    raw = b"".join(x.tobytes(order="F") for x in layers)
    n = layers[0].size
    for k, layer in enumerate(layers):
        if not np.array_equal(np.frombuffer(raw[k*n:(k+1)*n], dtype=np.uint8).reshape(layer.shape, order="F"), layer):
            raise ValueError("Layer serialization mismatch")
    meta = {
        "case": case,
        "dims": list(layers[0].shape),
        "spacing": list(original.header.get_zooms()[:3]),
        "focus": focus.tolist(),
        "modalities": MODALITIES,
        "scores": [r["dice"] for r in records],
        "maskVoxelCounts": [int(x.sum()) for x in layers[4:]],
        "sha256": hashlib.sha256(raw).hexdigest(),
        "cropOrigin": low.tolist(),
        "cropStop": high.tolist(),
        "attribution": f"Medical Segmentation Decathlon Task01 BrainTumour (BraTS 2016/2017), {case}. CC BY-SA 4.0. SegResNet model by Mohammad Sakib Hossain, pinned revision a2759f0.",
        "creditNote": "Cropped and normalized display MRI with recorded binary masks. Original scans and model weights are not redistributed."
    }
    meta["spacing"] = [float(x) for x in meta["spacing"]]
    return meta, base64.b64encode(gzip.compress(raw, mtime=0, compresslevel=6)).decode()


def json_script(key, obj):
    return f'<script id="{key}" type="application/json">{json.dumps(obj, separators=(",", ":")).replace("<", "\\u003c")}</script>'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("image_dir", type=Path)
    p.add_argument("baseline_dir", type=Path)
    p.add_argument("perturbation_dir", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    robust = json.loads((ROBUST / "results.json").read_text())
    if robust["protocol_sha256"] != sha(ROBUST / "protocol.json"):
        raise ValueError("Protocol digest mismatch")
    baseline_file = RESEARCH / "extended-output" / "extended-evaluation.json"
    if robust["source_evaluation_sha256"] != sha(baseline_file):
        raise ValueError("Baseline evaluation digest mismatch")
    baseline = {r["case"]: r for r in json.loads(baseline_file.read_text())["cases"]}
    jobs = {(r["case"], r["condition"]): r for r in robust["jobs"] if r["status"] == "complete"}
    ordered = sorted((j for j in jobs.values() if j["condition"] == CONDITIONS[0]), key=lambda j: (j["dice_delta"], j["case"]))
    if len(ordered) != 12:
        raise ValueError("Expected all 12 primary FLAIR jobs")
    chosen = [ordered[0]["case"], ordered[len(ordered)//2]["case"], ordered[-1]["case"]]
    chunks = [json_script("catalog", chosen)]
    for i, case in enumerate(chosen):
        meta, b64 = pack(case, args.image_dir, args.baseline_dir, args.perturbation_dir, baseline[case], jobs)
        chunks.extend([json_script(f"meta-{i}", meta), f'<script id="payload-{i}" type="application/octet-stream">{b64}</script>'])
        print(case, meta["scores"], meta["maskVoxelCounts"], meta["sha256"], flush=True)
    template = (HERE / "template.html").read_text()
    marker = '<script id="meta" type="application/json">__META__</script><script id="payload" type="application/octet-stream">__PAYLOAD__</script>'
    if template.count(marker) != 1:
        raise ValueError("Template placeholder invalid")
    args.output.write_text(template.replace(marker, "".join(chunks)))


if __name__ == "__main__":
    main()
