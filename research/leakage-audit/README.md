# Section MRI: pre-training scale-aware leakage audit

The original 72 hash-ranked source cases passed exact canonical publisher voxel-fingerprint matching and source/annotation geometry checks. Exact hashes alone, however, did not identify near-identical MRI intensities with case-specific positive scaling. A prespecified scale-aware screen blocked the split before any experimental model training or held-out predictions. This is an image-identity audit, not a claim of patient-level matching or novelty.

All 2,556 source-case pairs / 10,224 corresponding channel correlations were screened from a deterministic 5mm sample on the shared 1mm registered grid; threshold: any channel r ≥ 0.995. The known excluded 001/275 pair was correctly detected, with sampled correlations 0.9999998–0.9999999.

## Four flagged pairs outside the already excluded repeated-ID ranges

| Case pair | Original allocation | Min sampled r | Min full-resolution foreground r | Max relative scale-fit residual | Label voxels differing |
|---|---|---:|---:|---:|---:|
| BRATS_439 / BRATS_162 | train / test | 0.99999981 | 0.99999815 | 0.00057045 | 26,473 |
| BRATS_449 / BRATS_182 | train / train | 0.99999983 | 0.99999859 | 0.00053463 | 37,268 |
| BRATS_261 / BRATS_471 | train / train | 0.99999985 | 0.99999839 | 0.00048422 | 36,147 |
| BRATS_049 / BRATS_394 | validation / validation | 0.99999982 | 0.99999816 | 0.00056932 | 23,281 |

All 16 corresponding full-resolution channels across four flagged pairs had exactly identical nonzero foreground support. Full-resolution positive through-zero intensity-scale fits reproduced the images to very small relative L2 residuals. All four flagged pairs had differing public reference annotations despite the nearly identical scans. The known control pair had matching annotations. We did not attempt to identify subjects or infer which annotation was correct.

![Actual duplicate image and annotation disagreement](duplicate-pair.png)

Shown is an illustrative axial slice of the provisional train/test pair selected by maximum annotation disagreement. The source full-resolution FLAIR Pearson correlation is 0.999998884889 and whole-reference Dice is 0.899567392344; this is annotation overlap, not a model score. The figure is CC BY-SA 4.0 and independently reproduced from the exact source digests. Rebuild with `python research/leakage-audit/illustrate_pair.py /path/to/source/data research/leakage-audit/source-digests.json duplicate-pair.png` using NumPy, nibabel and Matplotlib.

[Initial audit evidence and reproducible scripts](initial-audit-evidence.zip) · [Independent full-resolution verification](independent-evidence.zip)

## Conservative decision, before outcomes
Both members of every flagged pair were excluded, without replacements or changes to retained ordering. This avoids keeping potentially repeated scans even within the same partition; notably one pair originally crossed train and held-out test.

Original: {'train': 48, 'validation': 12, 'test': 12}. Revised: {'train': 43, 'validation': 10, 'test': 11}, total 64. This revision depends exclusively on the predeclared image-identity threshold and does not use model predictions, Dice scores or label agreement for selection. The final revised cohort must pass a complete fresh duplicate audit before training.

## Scope and sources
Official Medical Segmentation Decathlon public data, Task01_BrainTumour, CC BY-SA 4.0, https://medicaldecathlon.com/ ; Antonelli et al. (2022), https://doi.org/10.1038/s41467-022-30695-9 . The source paper notes renamed case identifiers; without authoritative subject grouping this is only case-level and not independent-patient/site validation. Known duplicate ranges documented by MIC-DKFZ, https://huggingface.co/MIC-DKFZ/nnUNet_msd-braintumour . The original and revised case manifests, SHA-256 evidence, raw-source range retrieval index, exact four-channel publisher fingerprint checks, audit and full-resolution confirmation scripts/results are retained. No raw images or labels are redistributed.
