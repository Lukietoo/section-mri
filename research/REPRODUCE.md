# Reproduce the fixed 56-case benchmark

This is the complete eligible non-demo cohort on the model publisher's declared test split; publisher-known duplicates and gallery/sample IDs are excluded. No threshold adjustment or training on these test cases. All cases were included in the summary. The original 12-case subset is separately reported in INITIAL-12.md, not double-counted.

In a fresh Python 3.12 virtual environment, install numpy==2.3.5, nibabel==5.5.0, onnxruntime==1.32.0, requests==2.34.2. Download the pinned SegResNet ONNX file according to ../README-MODEL.md and verify the exact SHA-256 there. The archived index/digests are from the official ETag-pinned tar; the script retrieves only the 112 selected member byte ranges and verifies the saved hashes.

```sh
cd research
python fetch_extended_cases.py extended-input --max-headers 1500
# Use a fresh output directory: the committed extended-output directory contains read-only evidence and not the 56 raw output masks.
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python evaluate_extended.py extended-input /path/to/segresnet.onnx . reproduced-output
python summarize_extended.py reproduced-output RESULTS-reproduced.md
```

The reference annotations are not supplied to inference. The actual model input voxel hashes and split membership are audited, and output masks are compared with original annotations in the native grid. The model's declared training records do not establish external clinical validity. No original scans or model weights are included in Git. See ../README-SOURCE.md and ../DATA-LICENSE.md.
