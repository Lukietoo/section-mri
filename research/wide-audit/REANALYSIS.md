# Dataset-wide source-volume linkage and frozen-model reanalysis

**Research only.** Source-image similarity is not proof of patient identity, model training membership, clinical validity or external generalization.

## Source-only audit

All 484 annotated Medical Segmentation Decathlon Task01 BrainTumour scans were included; 1,936 sequence fingerprints matched the published split. The source-only screen compared 116,886 unordered case pairs in four sequences. It flagged 333 candidates for full-resolution confirmation using predeclared support overlap, foreground correlation, positive intensity scaling and normalized residual thresholds. All 333 were resolved: 114 confirmed, 219 rejected; no unresolved source errors. The 114 pair components are disjoint (228 case identifiers), including 48 links crossing the recorded split (23 test/train, 3 test/validation, 22 validation/train). Of the 72 published test identifiers, 26 are connected to a train or validation identifier. All 20 previously documented ID-range repeat controls were detected; 94 confirmed pairs fall outside these control ranges. This is not a claim of novelty. 108 of the 114 paired reference masks differ in voxel membership. No model scores entered the source-only audit.

## Post-hoc descriptive sensitivity analysis

The protocol was fixed during the source-only confirmation stage, before final confirmation was inspected; original frozen-model scores were already known. The original 56-case evaluation and nested 12-case experiment are unchanged. The subgroup is defined solely by the source-volume links and published train/validation/test IDs.

| Frozen-model group | N | Mean complete whole-tumor Dice | Median | Range |
|---|---:|---:|---:|---:|
| All original evaluated cases | 56 | .9116 | .9334 | .7668–.9658 |
| Confirmed source link to declared train/validation | 19 | .9319 | .9488 | .8044–.9658 |
| No confirmed source link to declared train/validation | 37 | .9012 | .9030 | .7668–.9645 |

| Nested paired group | N | Complete | FLAIR-zero | Paired change | T1ce-zero | Paired change |
|---|---:|---:|---:|---:|---:|---:|
| All original paired cases | 12 | .8964 | .6620 | −.2344 | .8801 | −.0163 |
| Confirmed source link | 5 | .9294 | .7438 | −.1856 | .9151 | −.0143 |
| No confirmed source link | 7 | .8728 | .6036 | −.2692 | .8551 | −.0177 |

The group difference in complete-input overlap is observational, not evidence of causal performance inflation. The published split is not proof of the model's actual historical training membership. A case without a confirmed link is not necessarily patient-independent, and the screen may miss differently registered scans, repeat visits and shared sites. Subgroups are small. The complete and missing-sequence results remain same-dataset exploratory evidence on tumor-positive, annotated research cases, not detection accuracy.

## Independently trained pilot

Before training, the separate candidate-sample screen excluded eight identifiers involved in four near-identical pairs and one additional identifier linked to a prior benchmark case. The locked pilot has 43 training, 9 validation, and 11 test cases. We crosschecked all 63 retained identifiers against the completed dataset-wide 114-pair component map: no confirmed component contains more than one retained pilot identifier. No membership or hyperparameter changes were made after lock. Patient/site independence is not established, and the four-model evaluation is separate from the frozen-model subgroup analysis.

## Reproduction

The archived source-only audit includes the fixed protocol, full candidate confirmation records, all case links, independent verification, scripts and data provenance. The accompanying `reanalyze_linkage.py` reconstructs graph components and the subgroup statistics from these records and the original frozen-model results, validating the fixed source digests and complete confirmation accounting. `linkage-by-case.csv` and `linkage-summary.json` contain all data used in the tables. No raw scans, original labels, or model weights are redistributed.

Data: Medical Segmentation Decathlon Task01 BrainTumour (BraTS), CC BY-SA 4.0. See the audit and original model attributions. Documented repeat controls: [MIC-DKFZ nnU-Net MSD model card](https://huggingface.co/MIC-DKFZ/nnUNet_msd-braintumour).
