# Section — matched-pilot viewer

This standalone research-only viewer opens the fixed first locked internal held-out case BRATS_342, first seed 17, selected **before** primary evaluation outcomes. It contains the original MRI display derivatives, reference annotation and six recorded masks from our two matched newly trained models across complete, FLAIR-zero and T1ce-zero inputs. It illustrates failure modes; it is not the 11-case cohort or a live inference engine. The original MRI stays displayed, never a fake replacement sequence.

Open `Section-MRI-Trained-Pilot.html` in Chromium. No server, network, upload or API required. Choose the eight overlay states and move the linked slices. Toggle **Errors** with any prediction to compare it voxel-by-voxel against the reference: green overlap, amber missed annotation, blue extra prediction. Error mode stays on when switching predictions and resets on reference/no overlay/reset. Original MRI, scores and slice coordinates do not change. The reported Dice values are whole-volume overlap values from this one case/seed, not diagnostic accuracy.

All source payload bytes are unchanged from the first verified viewer; only display controls and accurate matched-training source link changed. The fixed study selector is now a label rather than a one-option menu.

The predeclared primary result was negative: dropout's combined missing-sequence mean Dice 0.4025 vs baseline 0.4568 (paired change −0.0543); complete-input 0.4592 vs 0.6043. FLAIR-zero improved numerically, but the combined endpoint and complete-input tolerance failed. Do not use these models clinically or replace the frozen pretrained demo model.

## Actual verification

- Built only after all 132 locked actual primary rows were complete and independently verified. Exact input source/model/mask provenance and digests checked; full counts and Dice for six displayed masks recomputed from the original reference. Display crop preserves every mask voxel.
- Actual 1440×900 desktop and touch-emulated 390×844 Chromium tested all eight standard overlays plus six error overlays, every error category's sampled native canvas pixels, original numerical scores, original MRI sequence, locked slice selection, reset and no network/page errors.
- `Section-MRI-Trained-Pilot-Demo.mp4` is the original standard-overlay viewer’s continuous actual 1440×900 Chromium recording, 38.68 seconds, 25fps/967 frames. No cuts, sped-up segments, generated film or audio; capture-only cursor tracks the real pointer events.
- `test_pack.py` checks mask geometry and checksum rejection. `build.py` rejects incomplete evaluations and mismatched source/model/masks. `test_viewer.cjs` checks actual UI; `record_demo.cjs` records the real workflow. 
- SHA-256 HTML: 43c3466ef17f6ecc8fb73d92383450d7cfba6056c9183d82345bb6c4043575b3.
- SHA-256 demo: 35d270ab48d43cae45b53fa9891be77e9bb64b0099bdfad5edf64b5d8d4872f4.

## Attribution

Medical Segmentation Decathlon Task01 BrainTumour (BraTS 2016/2017), BRATS_342, https://medicaldecathlon.com/ and https://doi.org/10.1038/s41467-022-30695-9. Derived MRI images, reference display and predicted masks and demo that contains them are CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/). Original NIfTI files and source labels are not redistributed here. Research and educational use only; no diagnosis, treatment or real patient data. Code provided for reproducibility without implying a data-derived code license.

- Actual error-overlay video `media/trained-error-overlay-demo.mp4`: 1440×900, 34.12 seconds at 25fps (853 frames); only the 3.04-second opening wait was trimmed. Actual error toggle, switching six prediction states, fixed slices, original MRI modality, opacity, no network/page errors. SHA-256 1cefcc4e7b89001332f84f182c33f49f48c7b45cca1341f6169871bcff218371. `record_error_demo.cjs` reproduces the actual recording.
