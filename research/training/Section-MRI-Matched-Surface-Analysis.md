# Matched 3D MRI training pilot: exploratory boundary error analysis

**Post-hoc secondary analysis of already generated research masks.** This analysis was specified after the locked primary and validation Dice results were known; no model inference, training, threshold change, case selection, or revised primary endpoint. It is a descriptive same-dataset case-level comparison, not a clinical or independent-patient assessment.

## Method
All 132 fixed primary predictions and all 36 separate complete-input validation predictions were used. On the unchanged original RAS 1 mm source grid, verify the exact public reference SHA, exact already recorded compressed prediction SHA, reference/predicted/overlap voxel counts and Dice. Extract boundary voxel centers using six-connected binary erosion with foreground-edge padding. HD95 is the maximum of the two directed 95th-percentile nearest-boundary Euclidean distances; ASSD is the pooled mean of both directed distance sets, in physical mm. This is the exact prior Section surface-voxel method, not a claim of parity with any challenge evaluator. Empty masks are undefined, never silently excluded.

All **168/168** original prediction/reference count checks passed, then the original boundary implementation was run independently on every reconstructed stored mask. Maximum absolute independent recalculation disagreement: HD95 0.0e+00 mm; ASSD 0.0e+00 mm. Independent NumPy paired case-macro summaries also matched. Five analytic tests passed.

## Primary predictions (11 internal held-out case IDs, two seeds)
Mean each metric across both fixed seeds within a case, then equal-weight macro-average cases. For combined missing, average FLAIR-zero and T1ce-zero within seed/case as well. Lower boundary error is better; positive paired Δ (dropout minus complete training) means dropout worsened this boundary measure. These additional endpoints are exploratory, not the predeclared Dice endpoint.

| Input | Metric | Complete training (mm) | Dropout training (mm) | Mean paired Δ (mm) | Dropout worse cases |
|---|---|---:|---:|---:|---:|
| All sequences | HD95 | 69.27 | 78.49 | +9.21 | 10 |
| All sequences | ASSD | 21.08 | 28.39 | +7.31 | 11 |
| FLAIR zero | HD95 | 64.00 | 76.57 | +12.57 | 10 |
| FLAIR zero | ASSD | 16.87 | 28.12 | +11.25 | 11 |
| T1ce zero | HD95 | 70.64 | 78.91 | +8.27 | 10 |
| T1ce zero | ASSD | 21.67 | 29.96 | +8.29 | 11 |
| Missing mean | HD95 | 67.32 | 77.74 | +10.42 | 11 |
| Missing mean | ASSD | 19.27 | 29.04 | +9.77 | 11 |

## Separate complete-input validation diagnostic (9 case IDs, two seeds)
Not another held-out independent test; the fixed final models were used without tuning.

| Input | Metric | Complete training (mm) | Dropout training (mm) | Mean paired Δ (mm) | Dropout worse cases |
|---|---|---:|---:|---:|---:|
| All sequences | HD95 | 50.07 | 58.08 | +8.01 | 9 |
| All sequences | ASSD | 8.97 | 15.36 | +6.39 | 9 |

## Interpretation
- All sequences: paired dropout minus complete HD95 +9.21 mm and ASSD +7.31 mm.
- FLAIR zero: paired dropout minus complete HD95 +12.57 mm and ASSD +11.25 mm.
- T1ce zero: paired dropout minus complete HD95 +8.27 mm and ASSD +8.29 mm.
- Missing mean: paired dropout minus complete HD95 +10.42 mm and ASSD +9.77 mm.
- Separate validation/full: paired HD95 +8.01 mm and ASSD +6.39 mm.
- In the FLAIR-zero condition, the previously reported absolute Dice rose numerically by 0.061 (descriptive interval crossed zero), while HD95 and ASSD both worsened here. For the combined missing conditions both boundary measures worsened in all 11 held-out case IDs. This illustrates why a single overlap improvement can coexist with substantial boundary/extra-prediction errors.
- These are descriptive boundary distances from the same fixed models after the primary Dice analysis. Differences can reflect missed regions, extra predictions, or small tumors; they do not establish a causal mechanism. No thresholds or training settings were changed. The negative prespecified primary conclusion remains unchanged.
- Related explanatory note (separately post-hoc): relative degradation from each model’s own full-input score can look better even when absolute missing-input Dice is lower. See [relative-gap and volume error note](Section-MRI-Exploratory-Interpretation.md) and reproducible posthoc_relative_gap.py.

## Reproduce
Use original public source labels at the exact audited hashes and the **already generated** prediction NPZ masks from the complete primary/validation evidence archives. This supplementary artifact contains no raw MRI, source annotations, model weights, duplicate prediction archives or private data. The prediction hash/reference hash and exact integer counts are stored per metric row. From the research workspace with pinned Python/NumPy/nibabel/SciPy:

~~~sh
python -m unittest -v test_matched_surface_metrics.py
python matched_surface_metrics.py
python verify_matched_surface_metrics.py --legacy-method legacy_surface_metrics_reference.py
python make_matched_surface_report.py
python posthoc_relative_gap.py
~~~

- Posthoc specification SHA-256: f943362360bc06a42df3311e6845909e0a1c08acaaaddb2131548bf4a3b5b72d.
- Previous exact surface method source SHA-256: a63a888b2f11b809cff90a9b19ababf47b8d6ee48904b0f7b05a936c36767c9f.
- 168-row result SHA-256: 215c8c1e7de4264c5d23ea6f147d77367741c999ec34b3b139259bdf3b6988f4; independent verification SHA-256: 074803ff704e56fd63cb176afb77d590498a3d37f34f8161e37589fced89f80b.
- Per-prediction metrics: evidence/matched_surface/surface_metrics.csv; per-case paired differences and exact counts/refs: evidence/matched_surface/results.json.
- Medical Segmentation Decathlon Task01 BrainTumour public research dataset: CC BY-SA 4.0; https://medicaldecathlon.com/ ; https://doi.org/10.1038/s41467-022-30695-9 . No patient linkage or clinical validation claims.

### Offline public evidence consistency
No raw labels or distances are required to check the stored results against the exact already-generated prediction archives. This separate standard-library verifier checks all 168 stored rows, exact primary/validation source result and mask hashes, reference digest metadata, integer overlap/Dice counts, exact prior metric source digest, recorded full second-pass verification, and all paired case-macro means/medians/directions. It is **not** a new computation of physical boundary distances; the separate full independent legacy-method second pass performed that from the original public references.

From the repository research/training directory:
~~~sh
python verify_matched_surface_offline.py surface-evidence.zip primary-evidence.zip --validation validation-evidence.zip
~~~
A combined final primary+validation evidence archive may replace PRIMARY.zip without the validation flag. Actual complete and split archive layouts pass; targeted corrupted count, summary, method, source mask, and duplicated-row regressions reject.
