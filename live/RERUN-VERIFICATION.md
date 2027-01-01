# Rerun state and runtime privacy regression

Applies on top of Section PR #1 commit 097edd6c58cfee28ba4bfcbb3021d79f3fcee796.

## Before / after, actual local app
The prior tested cancellation implementation correctly cancelled a run started from a source-only page, but on a previously completed result page **Analyze again** left the prior blue mask and "Current run" metrics visible during the next run and even after cancellation. Reproduced with the real pinned model, then started and cancelled a second real CPU run. This is misleading research UI, not a change in model output.

The correction navigates a result-page rerun to the original source-only MRI after the server accepts the new job, and labels a displayed mismatched run as previous rather than current. Both the previous and cancelled result IDs return HTTP 404 after the new run. No stale mask or current-run metric is displayed on the source page. Both actual tests used the pinned public BRATS_075 source and real SegResNet computation. The final successful reproduction after the fix completed the first inference in 90.99 seconds measured model time on the contended cloud CPU; native output SHA-256 `45afac16d095734d1197f9d8a5e771ee5267385a2bd3858c1f6c9ee29f8459b6` matches the previous exact result. Actual browser started and cancelled the second job; no page errors or off-host browser requests.

## Native telemetry behavior
An initial post-fix test was interrupted by the executor blocking an attempted connection to the ONNX Runtime native Microsoft telemetry endpoint. That run is **not** counted as passing, and no successful upload occurred on that blocked attempt. Existing `ort.disable_telemetry_events()` was already called before session creation but the [pinned ONNX Runtime 1.32.0 privacy documentation](https://github.com/microsoft/onnxruntime/blob/v1.32.0/docs/Privacy.md#disabling-telemetry) explains that the API may not suppress initialization events. We explicitly set `ORT_DISABLE_TELEMETRY=1` before the native runtime import in all six committed inference/evaluation entry points, retaining the runtime API opt-out too. The actual post-fix test then ran to completion under the same restricted environment without triggering that telemetry policy block, with the native result digest unchanged. This is evidence for this runtime/configuration, not a universal OS/network traffic guarantee. The app accepts only pinned public research samples; no new patient data are handled.

## Other checks
Six robustness methodology tests reran successfully. All six runtime entrypoint files parse and set the opt-out before importing ONNX Runtime; both JS files pass syntax checks. No full 56-case/29-job reevaluation was run for the telemetry-only source adjustment; archived original study evidence stays unchanged.

Logs: `rerun-before.log` and `rerun-after-telemetry-off.log` are the completed real browser workflows; `telemetry-robustness-tests.log` is the methodology regression. No new weights or clinical claims.
