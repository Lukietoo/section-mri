# Whole annotated MSD duplicate-image audit

**Complete declared numerical screen and pair confirmation.**

Screened 484/484 annotated case IDs; 116,886 unordered case pairs evaluated with the fixed candidate criteria in protocol.json. 333 candidate pairs flagged (166 cross publisher split).
The CPU-only screen acquired 3,904,241,386 successful image-member bytes from exact public range requests and reused 849,127,766 already-verified official bytes without downloading them again. These counts exclude tar-index bytes, transient failed requests and later pair-confirmation fetches; no full tar archive or raw-image result bundle was retained.
Full-resolution source-image comparisons completed for 333/333 flags; 114 met every predeclared near-identical-image criterion, including 48 across publisher-declared case partitions. These are observed image pairs, not patient counts. 228 case IDs participate in the confirmed-pair graph, with 114 connected components (a graph summary, not verified subject groups).
114 of the completed confirmed pairs had no exact corresponding-channel canonical voxel SHA collision; cryptographic equality alone would not detect these.

219 flagged pairs completed full image comparisons but failed at least one confirmation criterion; 0 remain unresolved if the stage is incomplete. A shared foreground support pattern is only a screening flag (e.g., common image-processing masks can produce this). It is not by itself evidence of repeated scan content.

## Screening reasons and full-resolution outcomes
| Candidate reason | Flagged | Confirmed | Rejected | Unresolved |
|---|---:|---:|---:|---:|
| exact corresponding nonzero support sha | 195 | 0 | 195 | 0 |
| sampled corresponding correlation | 6 | 4 | 2 | 0 |
| sampled corresponding correlation + exact corresponding nonzero support sha | 132 | 110 | 22 | 0 |

## Confirmed split-pair counts
| Publisher partitions | Observed confirmed pairs |
|---|---:|
| test/test | 3 |
| test/train | 23 |
| test/val | 3 |
| train/train | 60 |
| train/val | 22 |
| val/val | 3 |

## Confirmed pair detail
| Case A | Case B | Split A/B | Minimum full foreground r | Max relative scale-fit L2 error | Reference/ref whole Dice |
|---|---|---|---:|---:|---:|
| BRATS_001 | BRATS_275 | train/train | 0.999999023 | 0.00055840 | 1.000000 |
| BRATS_002 | BRATS_293 | train/train | 0.999999066 | 0.00053018 | 1.000000 |
| BRATS_003 | BRATS_281 | val/train | 0.999999050 | 0.00056986 | 0.999997 |
| BRATS_004 | BRATS_284 | train/train | 0.999998832 | 0.00054297 | 0.999942 |
| BRATS_005 | BRATS_282 | test/test | 0.999998996 | 0.00055748 | 0.999988 |
| BRATS_006 | BRATS_283 | train/train | 0.999998853 | 0.00053321 | 0.999952 |
| BRATS_007 | BRATS_290 | val/test | 0.999998886 | 0.00051573 | 1.000000 |
| BRATS_008 | BRATS_279 | test/train | 0.999998879 | 0.00051769 | 0.999997 |
| BRATS_009 | BRATS_277 | train/train | 0.999998923 | 0.00050298 | 0.999917 |
| BRATS_010 | BRATS_278 | train/train | 0.999998884 | 0.00053933 | 1.000000 |
| BRATS_011 | BRATS_294 | train/test | 0.999998882 | 0.00050877 | 0.999985 |
| BRATS_012 | BRATS_287 | val/val | 0.999999090 | 0.00057343 | 0.999907 |
| BRATS_013 | BRATS_288 | train/train | 0.999999070 | 0.00055326 | 1.000000 |
| BRATS_014 | BRATS_286 | train/train | 0.999998975 | 0.00063381 | 0.999993 |
| BRATS_015 | BRATS_280 | train/train | 0.999998914 | 0.00052576 | 1.000000 |
| BRATS_016 | BRATS_289 | train/train | 0.999998996 | 0.00052496 | 0.999958 |
| BRATS_017 | BRATS_291 | train/train | 0.999998716 | 0.00046589 | 0.999995 |
| BRATS_018 | BRATS_276 | train/train | 0.999999021 | 0.00046136 | 0.999989 |
| BRATS_019 | BRATS_292 | train/test | 0.999998951 | 0.00048544 | 0.999990 |
| BRATS_020 | BRATS_285 | train/train | 0.999998957 | 0.00052231 | 0.999988 |
| BRATS_033 | BRATS_383 | train/val | 0.999997871 | 0.00055744 | 0.892877 |
| BRATS_035 | BRATS_384 | train/test | 0.999998495 | 0.00050456 | 0.882797 |
| BRATS_036 | BRATS_385 | train/train | 0.999997955 | 0.00048811 | 0.951476 |
| BRATS_037 | BRATS_386 | train/val | 0.999998831 | 0.00053175 | 0.906171 |
| BRATS_038 | BRATS_387 | test/train | 0.999998263 | 0.00046775 | 0.936286 |
| BRATS_040 | BRATS_388 | train/train | 0.999998100 | 0.00056016 | 0.933237 |
| BRATS_043 | BRATS_389 | train/train | 0.999997767 | 0.00049395 | 0.918195 |
| BRATS_044 | BRATS_390 | train/train | 0.999998883 | 0.00055893 | 0.855940 |
| BRATS_045 | BRATS_391 | train/train | 0.999998736 | 0.00053671 | 0.940201 |
| BRATS_046 | BRATS_392 | test/train | 0.999998431 | 0.00055367 | 0.944930 |
| BRATS_048 | BRATS_393 | train/val | 0.999997707 | 0.00054791 | 0.924880 |
| BRATS_049 | BRATS_394 | train/train | 0.999998159 | 0.00056932 | 0.908257 |
| BRATS_050 | BRATS_395 | train/test | 0.999998183 | 0.00052752 | 0.908921 |
| BRATS_051 | BRATS_396 | test/train | 0.999997885 | 0.00061953 | 0.961863 |
| BRATS_061 | BRATS_397 | train/train | 0.999998820 | 0.00061055 | 0.939078 |
| BRATS_063 | BRATS_398 | train/train | 0.999998766 | 0.00052676 | 0.911404 |
| BRATS_064 | BRATS_399 | train/train | 0.999997771 | 0.00048751 | 0.946718 |
| BRATS_065 | BRATS_400 | train/train | 0.999999019 | 0.00063785 | 0.865547 |
| BRATS_067 | BRATS_401 | val/train | 0.999998338 | 0.00050690 | 0.891531 |
| BRATS_079 | BRATS_402 | train/test | 0.999997638 | 0.00046085 | 0.898488 |
| BRATS_080 | BRATS_403 | train/train | 0.999998362 | 0.00045829 | 0.885294 |
| BRATS_082 | BRATS_404 | train/train | 0.999997723 | 0.00074936 | 0.879570 |
| BRATS_083 | BRATS_405 | train/train | 0.999998364 | 0.00046084 | 0.906489 |
| BRATS_084 | BRATS_406 | train/train | 0.999998072 | 0.00053872 | 0.824888 |
| BRATS_085 | BRATS_407 | train/train | 0.999998773 | 0.00049613 | 0.926108 |
| BRATS_087 | BRATS_408 | train/train | 0.999999078 | 0.00057031 | 0.745694 |
| BRATS_089 | BRATS_409 | test/train | 0.999998469 | 0.00061540 | 0.932233 |
| BRATS_091 | BRATS_410 | train/train | 0.999998398 | 0.00059267 | 0.959945 |
| BRATS_093 | BRATS_411 | test/val | 0.999998068 | 0.00053868 | 0.930882 |
| BRATS_094 | BRATS_412 | val/val | 0.999998656 | 0.00061206 | 0.931075 |
| BRATS_095 | BRATS_413 | test/train | 0.999999031 | 0.00053152 | 0.894863 |
| BRATS_098 | BRATS_415 | train/train | 0.999997212 | 0.00053619 | 0.948322 |
| BRATS_099 | BRATS_416 | train/train | 0.999998543 | 0.00041002 | 0.945041 |
| BRATS_102 | BRATS_418 | train/val | 0.999998939 | 0.00052417 | 0.881541 |
| BRATS_109 | BRATS_419 | train/train | 0.999998159 | 0.00056333 | 0.943201 |
| BRATS_110 | BRATS_420 | test/train | 0.999998273 | 0.00052526 | 0.946706 |
| BRATS_111 | BRATS_421 | train/train | 0.999998251 | 0.00049048 | 0.955265 |
| BRATS_113 | BRATS_422 | train/train | 0.999998267 | 0.00050429 | 0.964082 |
| BRATS_118 | BRATS_424 | train/train | 0.999999095 | 0.00063407 | 0.896449 |
| BRATS_127 | BRATS_425 | train/test | 0.999998636 | 0.00056601 | 0.945706 |
| BRATS_129 | BRATS_426 | train/train | 0.999997729 | 0.00056193 | 0.901765 |
| BRATS_131 | BRATS_427 | train/train | 0.999998033 | 0.00044090 | 0.906695 |
| BRATS_132 | BRATS_428 | train/val | 0.999998484 | 0.00038826 | 0.925792 |
| BRATS_133 | BRATS_429 | val/val | 0.999998088 | 0.00040835 | 0.878758 |
| BRATS_136 | BRATS_430 | train/val | 0.999998731 | 0.00049508 | 0.763740 |
| BRATS_137 | BRATS_431 | train/train | 0.999998995 | 0.00047697 | 0.895762 |
| BRATS_142 | BRATS_432 | test/train | 0.999998134 | 0.00066189 | 0.954206 |
| BRATS_145 | BRATS_433 | test/train | 0.999998492 | 0.00048234 | 0.954289 |
| BRATS_147 | BRATS_434 | train/val | 0.999998264 | 0.00044165 | 0.899392 |
| BRATS_154 | BRATS_435 | val/train | 0.999998776 | 0.00052604 | 0.926616 |
| BRATS_158 | BRATS_436 | train/train | 0.999998422 | 0.00058361 | 0.927703 |
| BRATS_159 | BRATS_437 | train/train | 0.999998398 | 0.00051204 | 0.921040 |
| BRATS_160 | BRATS_438 | train/val | 0.999998514 | 0.00047425 | 0.799418 |
| BRATS_162 | BRATS_439 | train/train | 0.999998153 | 0.00057045 | 0.899567 |
| BRATS_164 | BRATS_440 | test/train | 0.999998872 | 0.00052645 | 0.910118 |
| BRATS_165 | BRATS_441 | val/train | 0.999998779 | 0.00059703 | 0.927877 |
| BRATS_166 | BRATS_442 | train/val | 0.999997519 | 0.00053415 | 0.959313 |
| BRATS_167 | BRATS_443 | train/train | 0.999998343 | 0.00058398 | 0.916867 |
| BRATS_168 | BRATS_444 | train/val | 0.999997482 | 0.00051006 | 0.787385 |
| BRATS_172 | BRATS_445 | train/train | 0.999997976 | 0.00052326 | 0.953244 |
| BRATS_173 | BRATS_446 | train/train | 0.999998041 | 0.00061868 | 0.961501 |
| BRATS_174 | BRATS_447 | train/train | 0.999996719 | 0.00053411 | 0.948976 |
| BRATS_181 | BRATS_448 | test/train | 0.999997856 | 0.00053939 | 0.944468 |
| BRATS_182 | BRATS_449 | train/train | 0.999998593 | 0.00053463 | 0.939924 |
| BRATS_190 | BRATS_450 | train/train | 0.999998487 | 0.00054294 | 0.868856 |
| BRATS_191 | BRATS_451 | test/train | 0.999998100 | 0.00056499 | 0.960352 |
| BRATS_193 | BRATS_452 | test/train | 0.999998564 | 0.00056253 | 0.711947 |
| BRATS_195 | BRATS_453 | train/train | 0.999997214 | 0.00046089 | 0.875910 |
| BRATS_199 | BRATS_454 | train/train | 0.999999081 | 0.00058622 | 0.893885 |
| BRATS_200 | BRATS_455 | val/train | 0.999998548 | 0.00056906 | 0.939101 |
| BRATS_217 | BRATS_456 | train/val | 0.999997642 | 0.00053870 | 0.949113 |
| BRATS_220 | BRATS_457 | train/train | 0.999997771 | 0.00041613 | 0.834962 |
| BRATS_222 | BRATS_458 | train/train | 0.999998780 | 0.00052937 | 0.921837 |
| BRATS_224 | BRATS_459 | test/train | 0.999997726 | 0.00052176 | 0.725996 |
| BRATS_225 | BRATS_460 | train/train | 0.999998088 | 0.00053274 | 0.910106 |
| BRATS_229 | BRATS_461 | test/test | 0.999998088 | 0.00063969 | 0.922622 |
| BRATS_232 | BRATS_462 | train/val | 0.999996757 | 0.00052912 | 0.812375 |
| BRATS_234 | BRATS_463 | test/train | 0.999998260 | 0.00051277 | 0.956247 |
| BRATS_235 | BRATS_464 | train/test | 0.999998671 | 0.00049676 | 0.946610 |
| BRATS_237 | BRATS_465 | train/train | 0.999997307 | 0.00045968 | 0.940553 |
| BRATS_238 | BRATS_466 | test/train | 0.999996967 | 0.00054762 | 0.920514 |
| BRATS_244 | BRATS_467 | train/train | 0.999998463 | 0.00058007 | 0.940902 |
| BRATS_252 | BRATS_468 | val/train | 0.999996506 | 0.00047009 | 0.918926 |
| BRATS_255 | BRATS_469 | train/val | 0.999998093 | 0.00057956 | 0.955868 |
| BRATS_256 | BRATS_470 | train/val | 0.999997487 | 0.00057567 | 0.911015 |
| BRATS_261 | BRATS_471 | train/train | 0.999998390 | 0.00048422 | 0.958332 |
| BRATS_263 | BRATS_472 | val/train | 0.999998467 | 0.00061041 | 0.946296 |
| BRATS_264 | BRATS_473 | test/val | 0.999998807 | 0.00051421 | 0.877607 |
| BRATS_265 | BRATS_474 | train/train | 0.999998121 | 0.00057022 | 0.947319 |
| BRATS_266 | BRATS_475 | val/train | 0.999998440 | 0.00068396 | 0.951020 |
| BRATS_267 | BRATS_476 | test/test | 0.999997574 | 0.00047534 | 0.951692 |
| BRATS_271 | BRATS_477 | train/train | 0.999998509 | 0.00054876 | 0.861762 |
| BRATS_273 | BRATS_478 | train/train | 0.999998257 | 0.00052905 | 0.862495 |
| BRATS_274 | BRATS_479 | train/train | 0.999998559 | 0.00047315 | 0.924979 |

The previously documented control ranges are 001–020 and 275–294 (20 repeated scans reported, not a guaranteed numeric-offset mapping). We confirmed 20 pair links between those two ID ranges, covering 20/20 low-range IDs and 20/20 high-range IDs in completed comparisons. 94 observed confirmed pair links are outside the two-range cross-links; this is relative to the explicit documented control ranges, not a first-report or novelty claim.

## Relation to prior work
The known 20 intensity-shifted pairs and the cross-fold overlap reported in the [MIC-DKFZ nnU-Net MSD model card](https://huggingface.co/MIC-DKFZ/nnUNet_msd-braintumour) concern its own folds; they should not be transferred to this different case split. Confirmed numerical pairs outside that documented control list are additional relative to the list, not a novelty or first-report claim. [Huang et al. (2026)](https://doi.org/10.3389/fmed.2026.1955863) distinguish source-image near duplicates and patient/examination overlap in slice-level benchmarks, and [Isensee et al. (2024)](https://papers.miccai.org/miccai-2024/562-Paper2847.html) emphasize controlled validation. See [related work](RELATED-WORK.md).

## Limitations
Predeclared fixed registered-grid threshold, source canonical fingerprints verified. Near-identical intensities up to scale and support overlap are numerical evidence of similar images, not disclosure of subject identity, source hospital or acquisition time. Reference/reference Dice reflects differences in annotations of source images, not segmentation performance. No model scores or training results were used. The screen may miss shifts, resampling, different registration, longitudinal visits or other same-subject scans. Source anonymization prevents authoritative patient-level claims.

See [the evidence archive](source-audit-evidence.zip) for protocol.json, coverage.json, pair-screen.json, confirmation.json, descriptive-summary.json and the scripts for exact source provenance, candidate thresholds and all retained failure states. Data: Medical Segmentation Decathlon / BraTS, CC BY-SA 4.0. Raw images, source labels and private sparse vectors are not distributed.
