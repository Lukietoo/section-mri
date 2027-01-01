# Section · locally computed MRI overlays

This optional local research demo adds genuine on-demand CPU inference to the original
offline viewer. Open a fixed public research MRI, inspect its source sequences, select
**Analyze**, wait for the pinned pretrained SegResNet to run, then inspect the newly
calculated blue whole-tumor mask. The original amber reference annotation is independent
of the model input. The source-only preview does not include a precomputed model mask.

The offline static gallery is a separate fallback (precomputed model results); these files
do not modify it. This is a research demonstration on the four known tumor-positive
publisher-curated public examples, **not** a clinical tool, patient-upload workflow,
tumor presence/absence detector, or external model validation.

## Setup (free, no accounts or API keys)

This add-on archive contains the `live/` folder only. Copy it into the Section v0.3.1
project root, the directory containing the original `viewer.template.html`,
`build_gallery.py`, `run_prediction.py`, `evaluation-manifest.json`, and baseline
data/model attribution documents. The baseline viewer is a separate existing deliverable.
Use Python 3.12 and preferably a fresh virtual environment:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install numpy==2.3.5 nibabel==5.5.0 onnxruntime==1.32.0
mkdir -p evaluation-input
base='https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/resolve/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d'
# One fixed sample is enough. Download all four to enable the whole picker.
for case in BRATS_075 BRATS_095 BRATS_156 BRATS_238; do
  curl -fL "$base/samples/$case.nii.gz" -o "evaluation-input/$case.nii.gz"
  curl -fL "$base/samples/${case}_seg.nii.gz" -o "evaluation-input/${case}_seg.nii.gz"
done
curl -fL "$base/models/segresnet.onnx" -o evaluation-input/segresnet.onnx
python live/server.py --inputs evaluation-input --port 8765
```

Open **http://127.0.0.1:8765** in a recent Chromium browser. Internet access is needed only
for fetching the licensed research assets and dependencies above. The app HTTP interface stays on loopback. Section sets the documented ORT_DISABLE_TELEMETRY=1 before initializing ONNX Runtime to prevent native 1DS telemetry; the API opt-out is also applied. See the [pinned runtime privacy notice](https://github.com/microsoft/onnxruntime/blob/v1.32.0/docs/Privacy.md#disabling-telemetry). Press Ctrl+C in the running
terminal to stop the server (and terminate an active inference child). Use another local
port with `--port` if necessary. It intentionally binds only to 127.0.0.1 rather than
exposing the server on the network. Do not reverse-proxy or deploy this local demo publicly.

The model and sample weights/volumes are not redistributed in this add-on archive. The
manifest pins the exact original SHA-256 digests; missing pairs are omitted from the
selector and unexpected bytes cause failure, not a fake result.

## What Analyze actually does

1. Verify the exact selected public scan, annotation and pretrained model file hashes.
2. Spawn the unchanged `run_prediction.py` pipeline, with the verified MRI and weights as
   its only model inputs. It computes 160³ overlapping windows using the ONNX Runtime
   CPU provider, fixed threshold and one thread. No reference mask is passed to it.
3. Check the resulting native NIfTI grid, binary labels and geometry; compare with the
   separate dataset annotation only afterward. Reuse the original gallery packer for the
   display data. The browser verifies the packed volume SHA before drawing it.
4. Reveal the calculated result by default, with honest elapsed-run time and Dice
   **reference overlap**, not diagnosis or percent of patients correctly classified.

CPU time varies; the actual model usually takes tens of seconds to a few minutes rather
than a fixed fake progress bar. The status line reports the stage the server reached and
wall-clock elapsed time. There is one active job at a time; duplicate requests are refused.
While a job is active, use **Cancel** to stop that specific local run. The button is enabled only for the selected active case; the server keeps the analysis slot occupied until the child exits and temporary files are cleaned up. A cancelled run never exposes a result or a made-up score. Start Analyze again after cancellation. Stale and cross-origin requests cannot interrupt a newer job.

The previous result is replaced when a new run starts. Navigating to a result does not
compute again or pretend a precomputed mask is a live prediction.

The request API accepts only a small JSON object containing a known case ID, only from
the local viewer origin. It has no arbitrary path/upload route. Only temporary result
files are written and removed once the output is packed. Closing the server discards
its in-memory result. Errors are displayed as failures and the local terminal logs the
specific cause. There is no API, database, authentication or GPU infrastructure to manage.

## Verification

A real browser integration test spawns the actual Python server and presses Analyze;
it requires the pinned BRATS_075 MRI, annotation and ONNX weights (no mocks).

```sh
npm install --no-save playwright
npx playwright install chromium
CHROMIUM="$(node -e 'console.log(require("playwright").chromium.executablePath())')" \
  node live/test_live.cjs evaluation-input
```

Set `SECTION_EXPECT_EXACT=1` to additionally assert the historically observed native
BRATS_075 prediction SHA-256/voxel counts and Dice on the verified pinned CPU runtime.
Different numerical environments may not reproduce byte-for-byte results; the default
test checks the browser result against its actual server-computed mask data and verifies
source/model digests and reference count. Optionally provide
`SECTION_GALLERY=/path/to/Section-MRI-Gallery.html` to compare fresh cropped prediction
bytes against the previous offline generated gallery (same case and model).
`SECTION_CAPTURE_DIR` (an existing directory) collects actual source, analyzing, model
result and emulated touch-screen screenshots.

The separate optional `live/test_live_layout.cjs evaluation-input evaluation-output`
is a lightweight layout-only regression using the exact independently saved BRATS_075
prediction in `evaluation-output/BRATS_075_pred.nii.gz`; it is **not** a live inference
test and does not recompute model weights. See `live/VERIFICATION.md` for the actual
recorded test outcomes, source reconstruction after cloud reset and caveats.

## Source, license and credit

Data: Medical Segmentation Decathlon Task01 BrainTumour (BraTS 2016/2017), CC BY-SA 4.0
(https://creativecommons.org/licenses/by-sa/4.0/), https://medicaldecathlon.com/.
Simpson et al., 2019, https://arxiv.org/abs/1902.09063; Antonelli et al., 2022,
https://doi.org/10.1038/s41467-022-30695-9.
MRI/model sample mirror and pretrained SegResNet: Mohammad Sakib Hossain,
pinned revision a2759f030872aabc250ec6c6d6c0f7e7f0feee1d,
https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/tree/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d .
Architecture: Myronenko, 2018, https://arxiv.org/abs/1810.11654.
The source images and model masks are licensed research assets/derivatives; retain
attribution, note the display cropping and normalization modifications, and preserve
CC BY-SA 4.0 for redistributed data/derivatives. See the baseline
`README-SOURCE.md`, `README-MODEL.md`, `README-EVALUATION.md` for further details.
This add-on supplies no new trained weights and does not claim independent validation
or clinical efficacy.

### Lightweight recovered-source checks (no ONNX inference)

```sh
python live/test_source_only.py evaluation-input --gallery Section-MRI-Gallery.html
CHROMIUM="$(node -e 'console.log(require("playwright").chromium.executablePath())')" \
  node live/test_source_browser.cjs evaluation-input
CHROMIUM="$(node -e 'console.log(require("playwright").chromium.executablePath())')" \
  node live/test_result_layout_from_gallery.cjs Section-MRI-Gallery.html
```

The final command is a clearly labeled stored-mask layout fixture using the existing
gallery, not an Analyze run. The first two commands actually open the source-only
server, exercise route guards and three-plane browser source controls, and require
the local job to remain idle. None starts model inference.

## Final re-verification
The recovered source was independently re-tested end-to-end after the reset. Actual Analyze produced the exact prior pinned CPU mask and passed 3,110 pixel checks, linked viewer navigation, and touch emulation. See the final section of VERIFICATION.md and live-retest.log. The accompanying live demo is an actual recording; only the waiting interval was accelerated and labeled. The video is separate from the earlier offline gallery demo.

The cancellation regression exercises the actual local viewer and pinned weights: start, cancel a running CPU job, check cancelled result is unavailable, start again, reject a stale cancellation ID, and verify the completed model mask. A 390px touch-emulated browser also starts and cancels an actual analysis. Run `PYTHON=/path/to/venv/bin/python CHROMIUM=/path/to/chromium node live/test_cancel_live.cjs evaluation-input`.

Starting Analyze again from a prior result switches to the source-only study page while the new inference runs; cancelling returns to source-only with no falsely labeled current-run metric. The actual browser rerun-state regression uses the pinned model and verifies both result URLs are unavailable after a new run is cancelled.
