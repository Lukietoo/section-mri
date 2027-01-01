#!/usr/bin/env python3
"""Compute a research model prediction (whole tumour only) for a licensed four-sequence research MRI.
Input and model are publicly provided under CC BY-SA 4.0, not bundled.
Based on the model card's documented preprocessing and inference:
https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/blob/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d/README.md
Weights: SegResNet by Mohammad Sakib Hossain; architecture Myronenko (2018).
"""
import argparse
import hashlib
import itertools
import json
import pathlib
import platform
import time

import nibabel as nib
import numpy as np
# Set the documented full 1DS telemetry opt-out before runtime initialization.
import os
os.environ["ORT_DISABLE_TELEMETRY"] = "1"
import onnxruntime as ort
ort.disable_telemetry_events()

EXPECTED_SHA = "5304a90200c56e269d4f072f26da43a03cf24c138c8b74a466263a2d7a8971d7"
PATCH = 160
STRIDE = 80

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def starts(n):
    return list(range(0, n-PATCH, STRIDE)) + [n-PATCH]

def run(scan, model, output):
    if sha(model) != EXPECTED_SHA:
        raise ValueError("Unexpected model checksum")
    img = nib.load(scan)
    if len(img.shape) != 4 or img.shape[-1] != 4 or not np.allclose(img.header.get_zooms()[:3], [1,1,1], atol=1e-3):
        raise ValueError("Expected a registered 4-channel skull-stripped 1mm MRI")
    x = np.moveaxis(img.get_fdata(dtype=np.float32), -1, 0)
    if not np.isfinite(x).all():
        raise ValueError("MRI contains non-finite voxels")
    # Exact channel order, normalization and brain bounding box from the model card.
    for c in range(4):
        v = x[c] != 0
        values = x[c][v]
        if not len(values) or values.std() <= 0:
            raise ValueError("Empty or degenerate sequence")
        x[c][v] = (values - values.mean()) / values.std()
    brain = (x != 0).any(0)
    indices = np.nonzero(brain)
    box = tuple(slice(int(i.min()), int(i.max()) + 1) for i in indices)
    cropped = x[(slice(None), *box)].copy()
    shape = cropped.shape[1:]
    pad = [(max(0, PATCH-n)//2, max(0, PATCH-n)-max(0, PATCH-n)//2) for n in shape]
    padded = np.pad(cropped, [(0,0), *pad])
    sums = np.zeros(padded.shape[1:], dtype=np.float32)
    counts = np.zeros_like(sums, dtype=np.uint8)
    ort.disable_telemetry_events()
    so = ort.SessionOptions()
    so.intra_op_num_threads = 1
    so.inter_op_num_threads = 1
    so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    session = ort.InferenceSession(str(model), sess_options=so, providers=["CPUExecutionProvider"])
    inp = session.get_inputs()[0]
    if inp.name != "scans" or inp.shape != [1,4,160,160,160]:
        raise ValueError(f"Unexpected model input: {inp.name} {inp.shape}")
    windows = list(itertools.product(*(starts(n) for n in padded.shape[1:])))
    print("cropped", shape, "padding", pad, "windows", len(windows), flush=True)
    t0 = time.monotonic()
    for count, offsets in enumerate(windows, 1):
        slices = tuple(slice(s, s+PATCH) for s in offsets)
        patch = np.ascontiguousarray(padded[(slice(None), *slices)][None], dtype=np.float32)
        logits = session.run(["logits"], {"scans":patch})[0]
        if logits.shape != (1,3,PATCH,PATCH,PATCH) or not np.isfinite(logits).all():
            raise ValueError("Unexpected model output")
        # First output channel: whole tumour. Constant-weight averaging of logits
        # yields the equivalent binary threshold to sigmoid(mean(logits)) > 0.5.
        sums[slices] += logits[0,0]
        counts[slices] += 1
        print("window", count, "/",len(windows),"elapsed_s",round(time.monotonic()-t0,1),flush=True)
    if (counts == 0).any():
        raise AssertionError("Inference missed voxels")
    unpad = tuple(slice(a, a+n) for (a,_),n in zip(pad,shape))
    mask = np.zeros(brain.shape, dtype=np.uint8)
    mask[box] = (sums[unpad] > 0)
    # Empty predictions are valid model outputs; never silently exclude them from evaluation.
    result = nib.Nifti1Image(mask, img.affine)
    result.set_data_dtype(np.uint8)
    nib.save(result, output)
    reread = nib.load(output)
    assert reread.shape == img.shape[:3]
    assert np.allclose(reread.affine, img.affine)
    assert np.array_equal(np.asanyarray(reread.dataobj), mask)
    print(json.dumps({"case":scan.name,"scan_sha256":sha(scan),"model_sha256":sha(model),
                      "predicted_voxels":int(mask.sum()),"prediction_sha256":sha(output),
                      "roi":PATCH,"overlap":0.5,"windows":len(windows),
                      "threads":1,"inference_seconds":round(time.monotonic()-t0,2),
                      "onnxruntime":ort.__version__, "python":platform.python_version()}, indent=2))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scan", type=pathlib.Path)
    parser.add_argument("model",type=pathlib.Path)
    parser.add_argument("output",type=pathlib.Path)
    args=parser.parse_args()
    run(args.scan,args.model,args.output)
