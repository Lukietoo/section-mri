# Missing-sequence stress test: boundary error analysis

**Exploratory secondary analysis, not a new clinical assessment.** The same 12 fixed non-demo MSD Task01 BrainTumour cases and already-recorded complete-input, zero-FLAIR and zero-T1-post-contrast masks from the paired experiment were evaluated. No model weights, inference thresholds, input cases or original results changed. This analysis was added after seeing the Dice results and should not be treated as preregistered.

## Method

Verify all reference and prediction SHA-256 digests, canonical RAS grids, binary masks, reference/prediction/intersection voxel counts and Dice against the locked original results. Extract foreground boundary voxel centers by subtracting six-connected binary erosion from each binary whole-tumor mask; nearest-boundary distances use the physical voxel spacings in millimeters. HD95 is the maximum of the two directed 95th-percentile distances; ASSD is the pooled mean of both directed sets. This is an explicitly specified surface-voxel metric, not a claim of exact parity with any BraTS challenge evaluator. For empty masks distance metrics are undefined and are reported rather than assigned zero or silently discarded.

## Results

All 36 fixed masks came from the earlier independent frozen-model runs. Every reference/prediction/intersection count and Dice value matched the archived result. All 36 surface distances were defined.

| Condition (12 cases each) | Mean HD95 (mm) | Median HD95 (mm) | Mean ASSD (mm) |
|---|---:|---:|---:|
| Complete input | 5.89 | 3.38 | 1.31 |
| FLAIR zeroed | 15.24 | 8.25 | 5.56 |
| T1 post-contrast zeroed | 7.54 | 4.61 | 1.62 |

The paired mean increase in HD95 was **9.35 mm** for FLAIR zeroed (11/12 cases worsened), compared with **1.65 mm** for T1 post-contrast zeroed (8/12 worsened). Paired mean ASSD increases were respectively 4.25 and 0.31 mm. BRATS_157, the largest FLAIR-related Dice decline, also had HD95 rise from 7.35 to 56.22 mm. BRATS_218 improved from 12.00 to 6.71 mm in HD95 with FLAIR zeroed; the outcome is not uniform. These descriptive boundary distances corroborate the frozen-model overlap analysis, rather than providing an independent clinical or population-level claim.

## Reproduce

Use the source masks and logs in the original full evaluation and robustness experiment. The original scans and weights are not redistributed. From the repo root with Python, numpy 2.3.5, nibabel 5.5.0 and scipy 1.16.3:

```sh
python -m unittest discover -s research/robustness -p test_surface_metrics.py -v
python research/robustness/surface_metrics.py /path/to/official/extended-input /path/to/reproduced-complete-masks /path/to/robustness/out research/robustness/surface_metrics.csv
```

The complete reproducible per-mask measurements are in [surface_metrics.csv](surface_metrics.csv), with original prediction digests for traceability. Five analytic tests cover identity, anisotropic distances, edge geometry, empty masks, and invalid spacing. See the [original stress-test report](Section-MRI-Robustness-Report.md) and [data notices](../../DATA-LICENSE.md). This is a research-only comparison on a small same-dataset cohort of annotated tumor-positive cases, not diagnosis, detection accuracy, or clinical validation.
