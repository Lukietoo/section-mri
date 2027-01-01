# Section

An offline, research-only viewer for volumetric brain MRI and whole-tumor segmentation. Inspect four MRI sequences in synchronized axial, coronal and sagittal slices, compare real pretrained segmentation results with the dataset's reference annotation, and adjust overlay opacity and contrast.

![Section MRI viewer showing a public research study](media/viewer.png)

[Watch the offline gallery demo](media/demo.mp4) · [Watch the actual on-demand Analyze demo](media/live-demo.mp4)

## Run the viewer

Download `Section-MRI-Gallery.html` and open it in a recent Chromium browser. All four de-identified public research examples are bundled in the offline HTML. No registration, network, server, account, API, or upload is needed. The masks are precomputed from actual CPU model inference, not calculated inside this standalone viewer. The single-study version is `Section-MRI-Viewer.html`.

## Real local model inference

The optional [local viewer](live/README.md) runs the exact pinned pretrained SegResNet on demand for allowlisted public research studies, without uploading scans. An active Analyze run can be cancelled and restarted; the cancelled job never exposes a stale mask. The latest actual browser test started Analyze, ran CPU ONNX inference, and produced a fresh native mask that matched the previous independent prediction byte-for-byte. The test used two windows, 38.2 seconds of CPU model execution and 46.2 seconds end to end on this machine; not a general runtime estimate. During conversion to a 29-second actual demo, only the waiting interval was played at 6× and labeled.

![Actual live inference result](media/live-result.png)

## Research evaluation

**Important split-audit finding:** an intensity-scale-aware examination of the full 484-scan dataset confirmed 114 near-identical source-volume pairs, including 48 crossing the publisher's declared splits. Nineteen of the 56 frozen-model test cases have a confirmed numerical source link to a declared train/validation image. The original full-cohort mean remains 0.9116; the 37 cases with no confirmed such link average 0.9012 (19 linked cases: 0.9319). These observed differences are not a causal measure of leakage or proof of actual historical training membership. [Read the full source-linked reanalysis](research/wide-audit/REANALYSIS.md).

| Cohort | Whole-tumor Dice (mean) | Cases |
|---|---:|---:|
| Publisher-curated viewer examples | 0.9215 | 4 |
| Fixed initial non-demo subset | 0.8964 | 12 |
| All eligible non-demo cases (includes the 12) | 0.9116 | 56 |

The 56-case cohort excludes publisher demo IDs and known intensity-scaled repeated scan IDs from the model publisher's declared test split. All 56 completed, and all 224 canonical modality fingerprints matched the publisher's records. Three cases had Dice below 0.8. This is an evaluation of a **pretrained** 3D SegResNet model (not a new trained model), using Medical Segmentation Decathlon Task01 BrainTumour. This measures overlap on annotated, tumor-positive research cases; it is not detection accuracy, clinical sensitivity/specificity, or external validation. We audit published split records, not the historical training process.

[Full per-case evaluation](research/RESULTS.md) · [Reproduction and model attribution](README-MODEL.md) · [Data provenance](README-SOURCE.md)

## Missing-sequence robustness experiment

We predeclared a paired perturbation experiment on 12 fixed non-demo research cases from the above 56-case cohort. Same pretrained model, same complete-input normalization/crop and threshold, only one channel zeroed, no training or exclusions.

| Simulated input | Mean whole-tumor Dice (n=12) |
|---|---:|
| Complete | 0.8964 |
| FLAIR zero | 0.6620 |
| T1 post-contrast zero | 0.8801 |

FLAIR-zero mean paired change was −0.2344 (descriptive paired bootstrap 95% interval −0.3633 to −0.1215), with 11/12 cases declining. Removing T1 post-contrast had a smaller average change in whole-tumor overlap (−0.0163). All 24 primary and 4 fixed exploratory perturbations plus complete-input control ran. A simple T2 tensor substitution improved FLAIR-zero mean by 0.0297 on the predeclared four-case exploratory subset, but did not restore the complete-input result. These are synthetic perturbations of one frozen model, not actual missing acquisitions, clinical validity, or a novel method. No new model was trained in this frozen-model experiment.

[Full research report](research/robustness/Section-MRI-Robustness-Report.md) · [Experimental protocol](research/robustness/protocol.json) · [Reproducible evidence](research/robustness/evidence.zip) · [Proposed controlled modality-dropout training plan](research/robustness/Training-Pilot-Plan.md)

## Pre-training data leakage audit

An intensity-scale-aware audit of the original 72 proposed training-pilot studies found four near-identical MRI pairs missed by exact voxel fingerprints, including one pair crossing the provisional train/test partition. Independent full-resolution verification found identical nonzero foreground support in all 16 corresponding channels and minimum foreground Pearson correlation greater than 0.999998. Both IDs of every pair were excluded before any model training or held-out predictions, leaving a 43/10/11 revised case-level candidate set before the separate prior-source context screen; no patient identity or site independence claim. [Audit finding, actual image comparison and reproducibility evidence](research/leakage-audit/README.md).

[Download the two-page final research brief (PDF)](research/Section-MRI-Research-Brief.pdf).

## Dataset-wide source audit

All 116,886 unordered source-image pairs were screened, all 333 flags confirmed or rejected using full-resolution four-sequence comparisons, and all 1,936 published sequence fingerprints matched. Twenty previously documented repeated-range controls were confirmed; 94 confirmed pairs were outside those control ranges (not a novelty claim). Twenty-six of 72 publisher test IDs have a confirmed source-image link to train/validation. The 63 retained IDs of our separate locked training pilot do not share any confirmed pair component. These tests cannot establish patient or site independence.

[Complete source-only audit report](research/wide-audit/SOURCE-AUDIT.md) · [Auditable source code, protocols, and evidence](research/wide-audit/source-audit-evidence.zip) · [Case-level linkage reanalysis](research/wide-audit/REANALYSIS.md) · [Reanalysis code and results](research/wide-audit/reanalysis-evidence.zip).

The source-only audit also enables a deterministic [example future grouped training manifest](research/wide-audit/grouped/README.md) with one representative per confirmed component: 235/66/69 train/validation/test, 370 IDs total, 114 redundant IDs excluded. It is not a new untouched test set: 64 of 69 proposed test components have recorded project exposure; remaining IDs may also have historical exposure. No model was trained on this example.

## New matched training experiment: a negative result

We trained four new 3D SegResNet models (two fixed seeds, two matched arms; 4.7M parameters each), 275 optimizer updates per model on 43 training cases, with 9 validation and 11 internal held-out IDs. All 132 planned primary predictions were completed and independently recomputed against original source annotations and archived; this is not the pretrained model above.

| Fixed held-out input (11 cases; seed-averaged) | Complete training | Modality-dropout training | Paired change |
|---|---:|---:|---:|
| Complete | 0.6043 | 0.4592 | −0.1451 |
| FLAIR zero | 0.3111 | 0.3724 | +0.0614 |
| T1ce zero | 0.6025 | 0.4327 | −0.1699 |
| Combined missing inputs (primary) | 0.4568 | 0.4025 | −0.0543 |

Primary descriptive paired-case bootstrap 95% interval [−0.0947, −0.0166], 3/11 improved. The predeclared directional criterion failed; full-input quality also declined. This p=0.5 zero-dropout schedule is **not** an improvement under the compact, from-scratch training budget. No tuning or changing the main pretrained demo model. Small same-dataset case-level pilot only; no patient-independent or clinical validation.

**Separate predeclared validation-only diagnostic:** all 36 fixed-model complete-input predictions on the nine validation IDs were also independently verified. Complete-input mean Dice 0.7890 vs 0.6389 (paired change −0.1501; descriptive 95% paired-case bootstrap [−0.1787, −0.1209]; all nine worsened). This reproduces the full-input degradation direction on validation, not a second independent test; no new tuning or model updates. [Final training report](research/training/Section-MRI-Matched-Training-Final-Report.md) · [Validation-specific evidence](research/training/validation-evidence.zip).

[Full matched-training report](research/training/Section-MRI-Matched-Training-Primary-Report.md) · [All 132 masks, source, protocol, and verified evidence](research/training/primary-evidence.zip) · [Open the fixed illustrative trained-model viewer](Section-MRI-Trained-Pilot.html) · [Watch the actual viewer demo](media/trained-pilot-demo.mp4).

[Exploratory interpretation](research/training/Section-MRI-Exploratory-Interpretation.md): the combined relative decline from each arm's own complete-input baseline shrank, but absolute missing-input Dice and complete-input performance worsened. Reporting relative drop alone would therefore mislead. Post-hoc secondary description only; the predeclared primary criterion is unchanged. The public evidence verifier also reconstructs the matched schedules and modality-drop RNG, checks 1,100 fixed step records and all 168 evaluation weight references, with nine positive/negative tests.

The fixed viewer also has an **Errors** toggle on each recorded prediction: green overlap, amber missed annotation, blue extra prediction, on the unchanged source MRI. All six error modes were verified pixel-by-pixel at sampled native canvas coordinates in actual desktop/touch browsers. No additional inference or changes to predictions. [Watch the real error-overlay workflow](media/trained-error-overlay-demo.mp4), with only 3.04 seconds of initial loading trimmed.

![Paired training comparison](research/training/Section-MRI-Matched-Training-Results.svg)

## Explore model failure modes

Open `Section-MRI-Robustness.html` for a film-first tri-planar comparison of recorded masks from complete, zero-FLAIR and zero-post-contrast inputs in three illustrative studies. Slices and original MRI sequence stay fixed when the overlay changes. The cases were selected after evaluation for illustration, not for scoring. In the separate exploratory analysis of all 12 paired cases, mean boundary HD95 increased from 5.89 to 15.24 mm with FLAIR zeroed and to 7.54 mm with T1 post-contrast zeroed. [Reproduce boundary measurements](research/robustness/SURFACE-ANALYSIS.md) · [Viewer source and tests](research/robustness/viewer/README.md). [Watch the actual comparison demo](media/robustness-demo.mp4).

## Verify the saved evidence

Run `python research/verify_evidence.py` offline with Python 3. It verifies the fixed case sets, recorded voxel-count arithmetic, 29 archived mask digests, seven embedded study payloads, and traceability of the surface-metric rows. This checks consistency of committed evidence, not an independent rerun of inference.

## Implementation

- Vanilla JavaScript and Canvas; linked three-plane navigation using native voxel coordinates and spacing.
- Reproducible Python / NumPy / nibabel / ONNX Runtime inference, constant-weight overlapping 160³ windows and fixed threshold.
- SHA-256 checks of the embedded data, original source volumes and model weights, plus a published-split fingerprint audit.
- Actual Chromium end-to-end tests for all study switches, both masks, opacity, window/level, corrupted data handling, and orientation with an independent asymmetric phantom.

The 56-case experiment can be reproduced by running the scripts in `research/` using the exact pinned ONNX weights from [README-MODEL.md](README-MODEL.md). See [research/REPRODUCE.md](research/REPRODUCE.md). For the four-case gallery, see [README-EVALUATION.md](README-EVALUATION.md).

**Research and educational use only. Not for diagnosis, treatment, or use on real patient data.** The viewer is not a medical device.

## Attribution

Public dataset: Medical Segmentation Decathlon (MSD) Task01 BrainTumour / BraTS 2016 and 2017. Pretrained SegResNet model and sample mirror: Mohammad Sakib Hossain. Model architecture: Myronenko (2018). The derived MRI and mask data, including the demonstration video and screenshot that contain them, are CC BY-SA 4.0; see [DATA-LICENSE.md](DATA-LICENSE.md) and the full source/model notes. No model weights or original NIfTI patient scans are committed.
