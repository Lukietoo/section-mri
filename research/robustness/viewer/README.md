# Illustrative missing-sequence viewer

Open the standalone `Section-MRI-Robustness.html` from the repository root in Chromium. Choose a study, source MRI sequence, and overlay. The three views retain the selected coordinates and original source sequence while you switch between reference annotation, complete-input prediction, zero-FLAIR prediction and zero-T1-post-contrast prediction. Dice is the archived whole-volume score for the selected recorded mask; no inference is performed in this offline comparison.

The three examples were chosen **after** the 12-case experiment for illustration: largest FLAIR-related decline (BRATS_157), upper median change (BRATS_267) and largest improvement (BRATS_218). The full paired results, not this selected subset, are the source for aggregate findings.

The visible image is always the original complete MRI; only the recorded prediction mask changes depending on the selected simulated missing input. These are synthetic zero-channel tensor perturbations, not prospectively acquired missing sequences or a clinical tool.

## Rebuild

From the repository root with Python, numpy 2.3.5 and nibabel 5.5.0, reproduce the source cases and masks according to the [full evaluation instructions](../../REPRODUCE.md) and [robustness instructions](../README.md), then run:

```sh
python research/robustness/viewer/build.py /path/to/extended-input /path/to/complete-output /path/to/robustness/out Section-MRI-Robustness.html
```

All MRI and recorded mask SHA-256 digests, original labels, physical spatial alignment, full-volume Dice/voxel counts, cropped mask preservation, and payload checksum are verified. Source labels and predictions are not treated as image data. The displayed voxels and model/data derivatives are CC BY-SA 4.0, see [notices](../../../DATA-LICENSE.md).

## Actual app testing

```sh
# With Node, Playwright, and an existing Chromium binary.
CHROMIUM=/path/to/chromium node research/robustness/viewer/test.cjs
```

The browser test opens the real local viewer, changes case, MRI sequence, all five overlay states, and linked slice controls, checking sampled actual canvas pixels against the separately decoded arrays and exact archived Dice metadata, resets, no network/page errors, and corrupt-study recovery. Desktop 1440px and touch-emulated 390px passed. Physical mobile browsers and clinical scans were not tested. The comparison HTML was independently rebuilt byte-for-byte from verified scans and recorded masks.

The actual 35.08-second recording shows the three case selections, complete/reference/missing-sequence mask comparisons, slice navigation, image-sequence selection and opacity changes. The opening 2.08 seconds of the real 37.16-second recording were trimmed during conversion to H.264; all other timing is unchanged.
