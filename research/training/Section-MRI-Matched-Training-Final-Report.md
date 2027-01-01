# Section MRI: matched modality-dropout training pilot

**Research-only, case-level exploratory segmentation experiment.** New weights trained from scratch on publicly licensed MRI data; no clinical, independent-patient, site-generalization, or tumor-detection claims.

## Research question
Can zeroing a random training MRI modality improve whole-tumor segmentation when a test modality is absent, without materially reducing complete-input Dice? Both arms started from identical random weights and used the same patch order, architecture, optimizer and update budget. The missing-sequence sensitivity study of the released model motivated this test, but its prior evaluation case IDs were not reused; this is not proof of patient-level independence.

## Locked method
- 43 training, 9 validation and 11 held-out internal case IDs. The original 72 hash-ranked IDs were conservatively revised to exclude both members of each of four independently flagged scale-repeat pairs before any training or held-out prediction. A subsequent prior-12 source identity screen detected and excluded a fifth related candidate from validation, leaving a strict 63-case subset; no replacements or model-outcome-based exclusion. No test scores were used to select hyperparameters or compute budget.
- MONAI SegResNet 3D (4 input MRI channels, one whole-tumor output, 4,702,193 parameters), from scratch. Seeds 17, 29, 275 equal optimizer steps per arm/seed, batch one, 64³ input patches. Original architecture retained; compute budget locked using measured ten-step real train-only feasibility.
- Arm A received complete inputs. Arm B used an independent p=0.5 single-uniform-channel zero-drop schedule after per-channel nonzero z-normalization. Identical AdamW, Dice+BCE, fixed final weights and no spatial augmentation.
- Test: fixed whole-tumor reference (all nonzero labels), 64³ sliding windows with 32 stride, mean-logit >0; full MRI and zero FLAIR/T1ce. No missing-sequence synthesis; controlled tensor ablation, not prospective missing MRI acquisition.
- Free CPU only, 2 Torch threads, channels_last_3d, float32; locked protocol SHA-256 `5b491866fc8b7d053e99716ba69f62efe6b2e28e039bc869932a16b46a475ed1`.

## Results
Primary missing-modality mean paired Dice difference (dropout minus complete training): **-0.054** (descriptive case-bootstrap 95% interval [-0.095, -0.017]; 3/11 cases improved, 8 worsened).
Complete-input paired change: **-0.145**. The predeclared exploratory directional criterion (primary Δ>0 and complete-input Δ≥−0.03) **was not met**. This is not a clinical noninferiority or significance result.

| Input | Complete training Dice | Dropout training Dice | Paired Δ | Case-bootstrap 95% interval |
|---|---:|---:|---:|---:|
| full | 0.604 | 0.459 | -0.145 | [-0.173, -0.120] |
| flair_zero | 0.311 | 0.372 | +0.061 | [-0.009, +0.136] |
| t1ce_zero | 0.603 | 0.433 | -0.170 | [-0.204, -0.137] |
| missing-combined | 0.457 | 0.403 | -0.054 | [-0.095, -0.017] |

![Paired case means](Section-MRI-Matched-Training-Results.svg)

All 132 planned primary predictions were saved and independently recomputed against the original annotations (maximum absolute Dice disagreement 0.0e+00); no weak/empty cases removed. Paired seed/condition scores were averaged within each case, then equal-weight macro-averaged across fixed cases. Intervals use 10,000 deterministic case-level bootstrap draws; seeds and voxels were not treated as independent observations.

### Per-seed mean Dice (all cases)
| Seed | Arm | Full | FLAIR zero | T1ce zero |
|---:|---|---:|---:|---:|
| 17 | complete | 0.641 | 0.297 | 0.628 |
| 17 | dropout | 0.536 | 0.407 | 0.507 |
| 29 | complete | 0.568 | 0.326 | 0.578 |
| 29 | dropout | 0.382 | 0.338 | 0.358 |

### Per-case primary paired differences
| Case | Complete | Dropout | Δ |
|---|---:|---:|---:|
| BRATS_342 | 0.151 | 0.134 | -0.017 |
| BRATS_300 | 0.514 | 0.574 | +0.060 |
| BRATS_120 | 0.391 | 0.329 | -0.062 |
| BRATS_047 | 0.578 | 0.578 | +0.000 |
| BRATS_031 | 0.320 | 0.213 | -0.108 |
| BRATS_037 | 0.419 | 0.380 | -0.039 |
| BRATS_466 | 0.221 | 0.146 | -0.076 |
| BRATS_257 | 0.615 | 0.618 | +0.003 |
| BRATS_405 | 0.549 | 0.346 | -0.203 |
| BRATS_059 | 0.698 | 0.629 | -0.069 |
| BRATS_420 | 0.569 | 0.481 | -0.087 |

### Compute and optional stages
- Measured training active time: 83.1 minutes; primary inference 190.2 minutes.
- Empty predicted masks retained (Dice 0 when reference nonempty); detailed counts and absolute volume error are in the JSON summaries. All code, logs, case schedule, protocol and prediction digests are provided.
- Optional validation_full/full: 0.789 vs 0.639; paired change -0.150.
- secondary_missing: not fully completed and independently verified at report time; no aggregate claimed.

## Source integrity and leakage boundaries
- Official Medical Segmentation Decathlon Task01 archive (exact ETag pinned); 65 image/label pairs (revised candidates and two excluded positive controls) checked for source byte hash, publisher canonical four-channel voxel hashes, 1 mm registered geometry and matching annotation dimensions. Original data license CC BY-SA 4.0.
- Known repeated intensity-scaled case IDs 001–020 and 275–294 excluded. Across 1,953 candidate pairs / 7,812 channel correlations, none crossed the prespecified 0.995 threshold; positive control minimum correlation 1.000000, maximum candidate-pair channel correlation 0.993205. The screen detects nearly identical registered images with intensity scale differences; it is not a subject identity or longitudinal repeat-visit proof. The maximum retained pair 056/057 showed full-resolution foreground correlations 0.592–0.842 and relative scale-fit residuals 0.107–0.287; it remained below the prespecified threshold and no extra exclusion was made.
- Context-only identity comparison also screened the revised candidate IDs against 12 previously available public source scans; 756 retained pairs all actually screened with no remaining suspects after excluding candidate BRATS_235, near-identical to already outside-pilot BRATS_464. The screen and full-resolution confirmation used prior source images only, not prior labels/predictions/scores; this is not independence from all prior evaluation/demo scans.
- The source paper intentionally renamed brain case identifiers to avoid challenge mapping. No authoritative subject grouping was available. Accordingly these are distinct de-identified case IDs with a duplicate screen, not confirmed independent patients, institution hold-out or external validation.

## Additional source-link limitation (post-hoc)
The completed dataset-wide graph confirmed four source-image links from retained pilot IDs to earlier project data, despite no exact prior evaluated/demo case ID reuse: training BRATS_035/384 and BRATS_387/038, internal held-out BRATS_420/110 (prior 56-case frozen-model evaluation), and internal held-out BRATS_466/238 (prior demo). No link to the motivating fixed 12-case missing-input subset and no confirmed pair within the retained pilot cohort. All original 11 held-out cases remain in the locked primary, no retraining or outcome-based selection. This is not project-wide source-image independence or an untouched patient/site test set. [Exact source links and separate source-rule-only nine-case descriptive sensitivity](CROSS-PROJECT-SOURCE-LINKS.md).

## Post-hoc boundary results and clean-room reproducibility
Using all 168 fixed predictions, the same previously implemented six-connected surface-voxel method gave, for primary combined missing inputs, mean HD95 67.32→77.74 mm (+10.42) and ASSD 19.27→29.04 mm (+9.77), both worse on all 11 cases. FLAIR-zero's numerical Dice gain coexisted with worse boundary errors. The separate validation/full boundary direction was also worse. Every boundary value independently recomputed with the prior method; this exploratory analysis does not replace the locked primary Dice endpoint. [Full post-hoc boundary report](Section-MRI-Matched-Surface-Analysis.md).

In a fresh label-only replay, all 20 official reference label members (0.56 MB) were independently re-fetched from the pinned official dataset, verified against original source hashes, and all 168 saved masks produced identical original overlap counts and Dice (zero discrepancy) without model weights or inference. The complete 63-case normalized/cropped cache was also regenerated into a new disposable directory from previously acquired verified original source data; all 275/275 frozen file hashes matched and the original lock/audit/cache remained unchanged. [Clean-room verification and reproduction](REPRODUCE-FROZEN.md). These are reproducibility checks, not new model training, test outcomes or clinical validation.

## Limitations and next experiment
Small revised internal test, limited training updates on CPU, no negative cohort, no external data, single architecture/hyperparameter choice, artificial zeroing and one whole-tumor target. Modality dropout is an existing research method; this is a reproducible local comparison, not a claimed novel architecture or diagnostic product. A stronger follow-up needs verified patient/institution grouping, a larger independent cohort and sufficient training budget, with all protocol decisions and primary metrics locked before evaluation.

## Sources and attribution
- Medical Segmentation Decathlon: https://medicaldecathlon.com/ ; Antonelli et al. (2022), https://doi.org/10.1038/s41467-022-30695-9 ; CC BY-SA 4.0. Raw source MRI and annotations are not redistributed here.
- Known repeated scans: MIC-DKFZ nnU-Net model documentation, https://huggingface.co/MIC-DKFZ/nnUNet_msd-braintumour .
- SegResNet: Myronenko (2018), https://arxiv.org/abs/1810.11654 ; MONAI implementation, https://monai.readthedocs.io/en/stable/networks.html#segresnet .
- Modality dropout literature: Feng et al. (2023), https://doi.org/10.1007/s10278-023-00860-7 ; Shen & Gao (2019), https://doi.org/10.1007/978-3-030-20351-1_32 .
- Data-derived masks and trained weights in the research evidence use CC BY-SA 4.0 attribution to MSD/BraTS source. Code is supplied for reproducibility; no new code license grant inferred.

## Final optional validation diagnostic (separate from primary test)
The predeclared complete-input validation diagnostic completed all **36** predictions (9 validation case IDs × 2 matched seeds × 2 fixed arms). This stage was run only after the primary test was complete and independently verified, with no retraining, checkpoint selection, threshold tuning or model changes. Macro Dice: complete training **0.789**, dropout training **0.639**, paired change **-0.150** (descriptive case-bootstrap 95% [-0.179, -0.121]); all 9 validation cases showed lower mean complete-input Dice with dropout training. The validation finding repeats the direction of complete-input degradation in this modest training-budget pilot, but is **not another independent test or evidence of clinical generalization**. The optional T1/T2-missing stage was deliberately not run.

**Reproducibility:** all 168 generated prediction masks (132 primary + 36 optional validation, reported separately) were independently recomputed against the original public reference annotations with maximum absolute Dice disagreement 0. Both primary and validation paired case-macro endpoints and descriptive case bootstrap intervals were independently recomputed from exact integer overlap counts. The four matched final model weights are archived separately; raw MRI images and source reference labels are not included here.

![Per-case primary paired changes](Section-MRI-Paired-Case-Deltas.svg)

![Training-only optimization diagnostics](Section-MRI-Training-Traces.svg)
