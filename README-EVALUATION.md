# Reproducible pretrained-model research comparison

Section does not train a model. It runs the published SegResNet ONNX weights separately on four real de-identified, annotated Medical Segmentation Decathlon Task01 BrainTumour (BraTS 2016/2017) studies and displays the resulting precomputed masks. This is whole-tumor segmentation (including associated edema), not presence/absence detection or a clinical tool.

## Fixed sample set and provenance

All four sample cases made available in the pinned publisher release were selected before computation: BRATS_075, BRATS_095, BRATS_156, BRATS_238. No samples were removed or thresholds tuned. The source data and the model/data derivatives are CC BY-SA 4.0; see README-SOURCE.md and README-MODEL.md for full attribution, the [pinned model card](https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/blob/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d/README.md), and [license](https://creativecommons.org/licenses/by-sa/4.0/). The exact raw NIfTI and ONNX file digests are in evaluation-manifest.json. This archive does not redistribute the original NIfTI or model weights.

Published-record audit: the [publisher's pinned source repository](https://github.com/SakibHossain9999/Brain-Tumor-Segmentation-Mlops/tree/7a98459a40b685b090cac86c9e011f90f14e2250) contains a 340/72/72 train/validation/test split, per-sequence voxel fingerprints, and model digest in its manifest. We checked that all four sample IDs are in the declared test set, not train/validation; all 16 modality fingerprint hashes from the exact downloaded samples match those published, and none of those modality hashes appear in the corresponding train/validation fingerprint records. The actual ONNX bytes match the SegResNet digest in the same published repository. See split-audit.json.

This independently checks the publisher's published records and exact sample/model identity, **not** the historic training process, patient-level lineage across other datasets or suitability for clinical practice. The four cases are a publisher-curated subset of the declared holdout, not a representative population or an external test set. All have a tumor reference; specificity, false-negative patient detection and clinical sensitivity cannot be measured here. Dice is overlap of predicted voxels and annotation, not percent of patients diagnosed correctly.

## Run the evaluation

From this directory, use Python 3.12 in a virtual environment:

```sh
python -m pip install numpy==2.3.5 nibabel==5.5.0 onnxruntime==1.32.0
mkdir -p evaluation-input
base='https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/resolve/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d'
for case in BRATS_075 BRATS_095 BRATS_156 BRATS_238; do
  curl -fL "$base/samples/$case.nii.gz" -o "evaluation-input/$case.nii.gz"
  curl -fL "$base/samples/${case}_seg.nii.gz" -o "evaluation-input/${case}_seg.nii.gz"
done
curl -fL "$base/models/segresnet.onnx" -o evaluation-input/segresnet.onnx
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python evaluate_samples.py evaluation-input evaluation-output
python build_gallery.py evaluation-input evaluation-output Section-MRI-Gallery.html
```

All hashes are enforced before inference. Inference receives only MRI data and pinned weights, never the label; the label is read afterward and checked against the original spatial grid and prediction. Run the four-case evaluation to compute whole-volume binary Dice, intersection and missed/extra voxels for each case. Empty predictions remain valid and score zero when the reference is positive; failed inference is reported, not silently omitted. Raw masks and per-case logs are produced locally.

To repeat the published-record audit:
```sh
mkdir -p audit-records
repo='https://raw.githubusercontent.com/SakibHossain9999/Brain-Tumor-Segmentation-Mlops/7a98459a40b685b090cac86c9e011f90f14e2250'
curl -fL "$repo/splits/msd_split.json" -o audit-records/audit-msd_split.json
curl -fL "$repo/splits/msd_fingerprints.json" -o audit-records/audit-msd_fingerprints.json
curl -fL "$repo/models/manifest.json" -o audit-records/audit-manifest.json
python audit_split.py evaluation-input audit-records split-audit.json
```

## Viewer

The gallery is a standalone local file. Pick a study in the upper left, change sequence, scroll, click to link planes and toggle blue Model mask vs amber Reference mask. Switching studies resets controls and position to the computed prediction focus (a predicted voxel nearest its centroid; brain-grid center for an empty mask). Each case is loaded into the active volume on demand, with SHA-256 integrity checking, preserving all annotation and prediction voxels, including any outside the image foreground crop. Display intensities are independently 99.5th-percentile normalized, not scanner values. The viewer does not run ONNX or send data to a service.

All scan data and model weights are third-party licensed research assets. Credit the original creators, mark modifications, keep CC BY-SA 4.0 for the distributed derived MRI and masks. See README-SOURCE / README-MODEL for detailed credits.

## Observed results (2027-01-01 UTC)

Whole-tumor Dice computed with the binary lesion annotation in the entire original voxel grid. All four cases ran to completion; no exclusions.

| Case | Reference voxels | Predicted voxels | Missed voxels | Extra voxels | Dice | CPU inference time (s) |
|---|---:|---:|---:|---:|---:|---:|
| BRATS_075 | 126,609 | 131,623 | 7,250 | 12,264 | 0.9244 | 58.13 |
| BRATS_095 | 36,298 | 36,338 | 2,604 | 2,644 | 0.9277 | 43.08 |
| BRATS_156 | 222,612 | 195,639 | 31,432 | 4,459 | 0.9142 | 53.47 |
| BRATS_238 | 16,327 | 18,065 | 514 | 2,252 | 0.9196 | 58.30 |

**Mean case Dice: 0.9215 (n=4)**. Descriptive overlap only on the fixed publisher-curated same-dataset sample set, not diagnostic accuracy, population sensitivity/specificity, or evidence of real-world generalization. Inference used the exact pinned ONNX weights, CPU provider, one thread, two windows per case. The BRATS_075 prediction byte digest matched the earlier release exactly.

## Additional data caution

The MIC-DKFZ nnU-Net model card reports that MSD cases BRATS_001–020 and BRATS_275–294 repeat 20 scans with different intensity scale: https://huggingface.co/MIC-DKFZ/nnUNet_msd-braintumour . None of the four original Section cases fall in those reported ranges. Exact voxel fingerprints do not catch scale-shifted duplicates, and the model publisher compared architectures using declared test results. The four-case result must not be called untouched external validation or a patient-level accuracy measure. The separate fixed additional sample plan excludes all published demo IDs and these known duplicate ranges.
