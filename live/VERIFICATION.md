# Actual verification and recovery · 2027-01-01 UTC

## Genuine original live-inference test

One genuine on-demand local model run was performed, not a replay or a mocked API.

- Chromium desktop 1440×900 opened the source-only BRATS_075 research sample with three
  linked planes; model overlay absent. Reference toggle, sequence switch, slice step
  and selecting 095 then returning to 075 all passed.
- Unapproved case/path traversal, extra fields pretending upload, cross-origin POST
  and arbitrary file access rejected. A separate startup check intentionally supplied
  corrupted BRATS_075 bytes: SHA mismatch rejected before serving.
- Clicked Analyze through the actual browser. Server reported state running and measured
  elapsed time. Concurrent duplicate request rejected (409). No model overlay while the
  CPU job was active. No fake progress, preview or static lookup used for the result.
- Exact pinned pretrained SegResNet, ONNX Runtime 1.32.0, Python 3.12.16, NumPy 2.3.5,
  nibabel 5.5.0, CPU one thread; two 160³ windows. Inference took 187.98 seconds under
  contention; end-to-end job 204.0 seconds, not a general CPU performance estimate.
- Raw new prediction NIfTI SHA-256 matched earlier independent inference byte-for-byte:
  `45afac16d095734d1197f9d8a5e771ee5267385a2bd3858c1f6c9ee29f8459b6`.
  131,623 predicted voxels, 126,609 reference, 119,359 intersection; Dice
  0.9244322934415564, descriptive voxel overlap only on this single fixed research sample.
- Browser automatically opened the actual new result. Crop RAS geometry and 3,110
  source/overlay pixels checked against the packed binary data. Cropped predicted
  mask SHA-256 `89f5c1df97adb1524b33b8ac7be67610fec09db7aac421bd5d4b5e381a11e2d6`
  matched earlier offline gallery payload exactly. Full packed volume SHA-256
  `bef9e07b9a2986ef44d7741d3b803b8302d2924731bf3d7f8be8b90eb19df032`.
- Desktop mask switching and real same-result 390px touch-emulated browser controls
  (reference/model switches, sequence selection) passed. No page errors, no horizontal
  overflow, no off-host browser requests. Physical phone/Safari, GPU speed, unseen scans,
  all four live analyses and clinical use not tested. The alternate case preview was
  exercised without incurring another CPU inference.
- The server process exited after tests; no further expensive inference was launched.
  ONNX Runtime emitted an initialization warning that it could not persist its telemetry
  device ID; the existing inference pipeline disables its telemetry before creating
  the CPU session. The app makes no remote asset calls after setup; no packet-level
  native dependency network audit was performed.

## Layout-only follow-up and recovery

The real result screenshot showed the footer below fold, so the duplicated case kicker
was hidden and board height tightened slightly for laptop viewports. This changes
only HTML/CSS layout, not the endpoint/UI inference logic, model, data or mask mapping.
The separate `test_live_layout.cjs` harness loads the independently saved, byte-identical
result from the earlier evaluation, verifies its NIfTI SHA, and measures Reset and
research-not-for-diagnosis footer positions in actual Chromium viewports. First
layout-only run: 1440×900 and 1280×720 passed; 1024×768 footer was 12px below the fold.
Compact board height was tightened another 20px. The cloud computer disconnected
during the subsequent layout run/packaging; its result was not recovered.

The disconnection reset scratch and **lost the original unsaved code and screenshot
files**. The original actual ONNX/browser test above was observed before that reset.
This source-only archive reconstructs the implementation/test files from the exact
prior tool-call text, including the CSS adjustments and a corrected test timeout
argument. Historical original source hashes were not recorded; therefore the recovered
source is not asserted byte-for-byte identical to the original tested iteration.
Reconstructed server passed Python syntax checks; reconstructed JavaScript/test files
passed Node syntax checks. A fresh no-compute source/layout browser check and a future
single-run integration retest can verify the recovered artifact independently. Preserve
the verified earlier model result as historical evidence only, not a claim that the
reconstructed artifact re-ran the model.

**No fresh live demo video was recorded.** The observed screenshots were lost on reset.
The previously delivered continuous gallery demo shows precomputed results only. Do
not describe the gallery recording as a live inference demonstration or create
retrospective screenshots claiming to be from the original actual run.

## Recovered artifact: new actual no-inference verification

After durable source recovery, fetched only exact public BRATS_075 scan/reference
from the pinned release, and reused the same checksum-matching model file (not run).
A separate actual loopback HTTP regression `live/test_source_only.py` passed.
Source preview dimensions [154,188,139] RAS; reference 126,609 voxels; exact first
five layers equal the earlier offline gallery source bytes (four scans + reference,
no prediction). Source packed SHA-256
`29e78c5c0ea10be967f3fef29b33a5a5641cee2d5282f062a313d4fb029a5667`.
Unapproved paths/case IDs, extra fields, wrong Host, wrong Origin, wrong content
type, arbitrary file/absent output access and corrupt-source startup rejected.
Job stayed idle; the model was not started.

Actual Chromium source-only browser `live/test_source_browser.cjs` passed
1440×900, 1280×720, 1024×768 desktop and 390×844 emulated touch. All used real
local server pages, reference mask, sequence selection, slice and reset controls.
No model mask existed before Analyze; Analyze was deliberately not pressed because
the separate research experiment was running. No off-host HTTP requests or page
errors; no horizontal overflow; Reset and diagnosis disclaimer remained visible
at the three desktop viewports. `test-capture/source-only-*.png` are new actual
recovered source-preview screenshots, not live inference outputs.

The new `live/test_result_layout_from_gallery.cjs` harness uses the exact prior
static gallery payload with matching packed and cropped-mask SHA (same bytes as
the original live result). It explicitly labels the historical mask as a layout-only
fixture, disables Analyze, and removes the live status script. Actual Chromium
compact result layout passed: footer bottom y=888.33 at 1440×900, y=682.19 at
1280×720, y=760.19 at 1024×768, all controls visible. Captures
`test-capture/layout-only-static-mask-*.png` are **fixtures only, not freshly
calculated model output**. No model inference or NIfTI reconstruction was performed
for this layout test.

Original second layout attempt log was recovered: it failed reading the input
file because the old scratch directory disappeared during the cloud reset, not
because of a viewer regression. The new actual lightweight checks above cover the
reconstructed source preview and final result layout separately. Recovered Analyze
end-to-end has not been rerun; do not present the historical result as a new run
of this reconstructed source. See the retained exact command outputs
`RECOVERED-SOURCE-TEST.txt`, `RECOVERED-BROWSER-TEST.txt`, and
`RECOVERED-LAYOUT-TEST.txt`.

## Final recovered-source actual inference retest (2027-01-01 UTC)

The rebuilt implementation was subsequently re-tested on the actual local viewer, so the final recovered source is now independently verified, not merely inferred from the pre-reset run.

- Tested exact reconstructed server.py SHA-256 0c56738939633b3626569b6f3c02a49fad6af0e931c2cd8b90d0458a64bab250 and live.js SHA-256 04cdbaba3767b542f6f6856417a3114f7c0229e7bae3d88bf5353583b40fcbdc, with unchanged baseline helpers and verified assets.
- Actual Chromium clicked Analyze after interacting with source previews (075 and 095). Unsupported case, arbitrary path, and cross-origin requests refused; duplicate Analyze returned 409; no model mask exposed before computation completed.
- Actual CPU ONNX single-thread, two windows, inference 38.2s and end-to-end 46.2s on this run (not guaranteed on other hardware). Fresh prediction SHA-256 **45afac16d095734d1197f9d8a5e771ee5267385a2bd3858c1f6c9ee29f8459b6** exactly matched earlier source evaluation. 131,623 predicted voxels, 126,609 reference, 119,359 overlap, Dice 0.9244322934415564.
- Browser rechecked packed and predicted layer checksums (prediction SHA 89f5c1df97adb1524b33b8ac7be67610fec09db7aac421bd5d4b5e381a11e2d6), 3,110 rendered raster pixels, RAS orientation, actual reference/prediction controls, and same returned result on touch-emulated 390px browser. Zero page errors or off-host HTTP browser requests. Test process exited successfully.
- Actual runtime screenshots available in live-capture/ and log live-retest.log. Recorded with the separate test_live_record.cjs harness (same integration assertions, recording-only visible cursor follows actual pointer events and short pauses). The gallery baseline remains unchanged. No actual physical-phone test, external clinical validation, or tumor-negative detection test.
- Fresh 29.16s H.264 1440×900, 25 fps continuous browser recording: trimmed initial blank and played ONLY the CPU waiting interval at 6× (label visible). Actual 46.2s elapsed displayed in the app; all frames derive from actual app operation, no synthetic progress or slideshow. Full decoded stream passed, sampled actions visually inspected.
