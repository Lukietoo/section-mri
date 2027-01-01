# Section MRI — frozen-model missing-sequence robustness pilot

**Research only. Not a diagnostic or screening tool. No new model was trained.**

## Question and locked method

How much does simulated missing FLAIR or T1ce change the frozen four-channel SegResNet whole-tumor Dice for a previously fixed 12-case non-demo public MRI sample?

Protocol SHA-256: 421c115196130e8a496025b291d488152b5031c078cbc25fd75e67711b22c31b. Same previously fixed 12 non-demo MSD test-manifest IDs; no score-based selection. Existing baseline was known before this pilot. The 56-case parent evaluation is not the denominator of this ablation.

The frozen four-channel SegResNet ONNX model received complete-input per-sequence z-normalization, the same complete-input crop and the same 160³ sliding windows, then either normalized FLAIR or T1ce was set to zero. Only the selected input channel changed, and the full-image reference labels were used only after prediction. No weights or thresholds changed. Whole-tumor Dice is 2×intersection/(predicted+reference foreground), with each case equally weighted. The full-volume reference is positive for every case; an empty predicted mask receives zero Dice.

The original complete-input crop uses all four sequences; this isolates model input dependency and is not proof of handling prospectively missing acquisitions. T2 copy into FLAIR, if run, is a synthetic tensor substitution—not an actual FLAIR image or medical recommendation.

## Verification and results

Complete-input control on BRATS_267: **exact voxel match to saved parent mask**. Primary conditions: 12/12 FLAIR-zero; 12/12 T1ce-zero. No pooled mean is calculated for an incomplete condition.

| Condition | n | Mean Dice | Same-case full input | Mean paired Δ | 95% paired bootstrap interval of Δ | Lower / same / higher |
|---|---:|---:|---:|---:|---:|---:|
| FLAIR zero | 12 | 0.6620 | 0.8964 | -0.2344 | [-0.3633, -0.1215] | 11 / 0 / 1 |
| T1ce zero | 12 | 0.8801 | 0.8964 | -0.0163 | [-0.0400, +0.0053] | 8 / 0 / 4 |
| FLAIR slot ← T2 (exploratory) | 4 | 0.7568 | 0.9313 | -0.1744 | [-0.2458, -0.1126] | 4 / 0 / 0 |

Intervals are deterministic percentile bootstrap summaries of paired differences (10,000 resamples, seed 1729) rather than confirmatory inference or external clinical estimates. Small known same-dataset cohort, no multiplicity-adjusted claims.

Primary directional hypothesis (both removals reduce mean paired WT Dice): **observed in this pilot**. The descriptive FLAIR-zero minus T1ce-zero mean difference is -0.2181. Causality beyond this controlled model input intervention is not claimed.

Exploratory fixed four-case comparison: zeroed FLAIR mean 0.7271, T2 copy mean 0.7568; copy-minus-zero Δ +0.0297, improved in 3/4. This fixed pilot cannot establish whether copy substitution generalizes; we did not tune or choose a final imputation rule.

### Individual cases (all fixed IDs)

| Case | Full-input Dice | FLAIR zero | T1ce zero | Copy T2 (first four) |
|---|---:|---:|---:|---:|
| BRATS_267 | 0.9645 | 0.8165 | 0.9589 | 0.7804 |
| BRATS_229 | 0.9291 | 0.8005 | 0.9189 | 0.8218 |
| BRATS_228 | 0.8826 | 0.5237 | 0.7731 | 0.5941 |
| BRATS_089 | 0.9488 | 0.7678 | 0.9576 | 0.8309 |
| BRATS_191 | 0.9639 | 0.8384 | 0.9487 | — |
| BRATS_093 | 0.9445 | 0.7647 | 0.9501 | — |
| BRATS_464 | 0.9454 | 0.9072 | 0.9400 | — |
| BRATS_157 | 0.8290 | 0.0552 | 0.7824 | — |
| BRATS_197 | 0.7801 | 0.3594 | 0.7824 | — |
| BRATS_218 | 0.7822 | 0.8645 | 0.8413 | — |
| BRATS_327 | 0.9418 | 0.8053 | 0.9286 | — |
| BRATS_264 | 0.8444 | 0.4408 | 0.7788 | — |

All case-level Dice, false-positive/false-negative voxel counts, recall, precision, volumes, same-model mask agreement, inference time and prediction hashes are captured in per_case.csv and results.json. Any failed jobs are retained; no dropped or substituted cases.

## Interpretation and next research experiment

This is a reproducible baseline for an existing research problem, not a novel missing-modality model. It measures sensitivity of one frozen pretrained architecture on controlled perturbations. Real missing acquisitions, diagnostic cohorts, different scanner sites, tumor-negative data, and clinical endpoints remain untested. Exact known duplicate exclusions and publisher split fingerprints do not prove absence of all patient/site overlap. No medical decisions should be based on this viewer or these masks.

A subsequent controlled study should compare the same architecture and training budget with/without training-time modality dropout, identical preprocessing/loss and several predeclared training seeds. Group repeat visits/duplicates at patient level; train and tune only on disjoint training/validation groups, freezing all choices before untouched external testing. Use sequence dropout on normalized inputs during training, choose drop probabilities on validation only, and report paired whole-tumor, tumor-core and enhancing-tumor metrics only after verifying label definitions and output semantics. Compare full-input accuracy alongside predeclared missing-sequence conditions, case-level failure rates and runtime. Reserve a genuinely untouched study set; the current 12 have been inspected and the 56 complete-input scores are already known. No new training was executed in this pilot.

## Primary literature

- [Feng X et al. Brain Tumor Segmentation for Multi-Modal MRI with Missing Information. J Digit Imaging 2023. 36:2075–2087.](https://doi.org/10.1007/s10278-023-00860-7) — Original sequence-dropout study compared zeroed missing channels with and without training-time sequence dropout; this motivates a frozen-model zero-ablation baseline.
- [Shen Y, Gao M. Brain Tumor Segmentation on MRI with Missing Modalities. IPMI 2019:417–428.](https://doi.org/10.1007/978-3-030-20351-1_32) — Their model uses channel-independent encoding, feature fusion and channel dropout; their results support studying dependence on which channel is absent.
- [BraSyn challenge: Brain MR Image Synthesis for Tumor Segmentation (2023).](https://pmc.ncbi.nlm.nih.gov/articles/PMC10441440/) — Primary challenge description identifies incomplete MRI protocols as motivation for image synthesis research. We do not synthesize missing images here.
- [Havaei et al., HeMIS: Hetero-Modal Image Segmentation (MICCAI 2016)](https://arxiv.org/abs/1607.05194) — prior work learns shared modality embeddings rather than requiring explicit image imputation; another comparator for a later research study.

## Data and model provenance

Images and annotations: [Medical Segmentation Decathlon Task01 BrainTumour](http://medicaldecathlon.com/), BraTS public 2016/2017 data, CC BY-SA 4.0. The parent evaluation evidence documents source archive ETag, tar member ranges and byte hashes, publisher-declared test split, per-sequence canonical fingerprints, exclusions of known repeated scans, and all 56 baseline masks. Each of the 12 original images, reference masks and saved parent predictions has been checked against its parent hash. Model: pretrained SegResNet weights by Mohammad Sakib Hossain (architecture Myronenko), [pinned model card](https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/blob/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d/README.md), CC BY-SA 4.0; weights and original images not bundled. Derived predictions are marked as research masks and licensed under CC BY-SA 4.0.

Runtime: Python 3.12.16, NumPy 2.3.5, nibabel 5.5.0, ONNX Runtime 1.32.0, single CPU inference thread. Model SHA-256: 5304a90200c56e269d4f072f26da43a03cf24c138c8b74a466263a2d7a8971d7.

See README.md for commands and exact source/evidence requirements.
