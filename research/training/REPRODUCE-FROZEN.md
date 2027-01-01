# Clean-room verification and reproduction

The archived model experiment is a completed, **immutable historical run**. Distinguish checking stored evidence, checking actual saved masks against official references, and rerunning the training/inference pipeline. Do not overwrite the original archived audit or modify the locked protocol to claim an exact replay.

## 1. Quick offline consistency check

From the repository root, with Python 3.12:

```sh
python -m venv .verify-env
. .verify-env/bin/activate
pip install numpy==2.3.5
python research/verify_all.py
```

This checks the earlier frozen-model evidence, all 333 stored source-pair confirmation records and reanalysis, all 132 primary + 36 validation rows, stored prediction digests and integer Dice arithmetic, independently reproduced paired bootstrap and source-only training-schedule/weight-reference metadata, and grouped/source-link manifest consistency, stored 168-row post-hoc boundary summaries, and the recorded full cache-rebuild proof. Browser UI tests are separate. Neither raw images/labels nor weights are downloaded for this mode. It is not an independent calculation of the model's output or clinical performance.

## 2. Actual saved-mask replay with original public reference labels

The new `replay_reference_overlap.py` does not run Torch, load model weights or require the original MRI volumes. It verifies the public archive/dataset identities, obtains only the 20 label members for the 11 fixed held-out IDs and 9 validation IDs via exact pinned ETag/Content-Range requests if explicitly asked, checks original label SHA and geometry, decodes the already recorded NPZ masks, and independently recomputes every full-volume reference/prediction/overlap count and Dice. The archives remain read-only. An existing wrong-digest label fails rather than being silently replaced.

Install the lightweight verifier dependencies and use a new disposable local labels directory, not a clinic/patient-data folder:

```sh
pip install numpy==2.3.5 nibabel==5.5.0
python research/training/replay_reference_overlap.py --labels-dir ./local-reference-labels --fetch --out ./local-reference-replay.json
```

If exact original public labels are already available locally (named BRATS_xxx_seg.nii.gz), omit `--fetch`. No network requests occur in that mode. Never commit the downloaded original labels or raw scans.

**Actual clean-room replay:** freshly fetched all 20 official label members from the pinned public MSD archive into a new directory (563,833 bytes, about 0.56 MB, not the 7.6 GB archive), verified each SHA against the immutable locked audit, then checked all 132 primary and 36 separate validation masks; maximum absolute Dice disagreement 0. Four additional positive/negative tests pass (wrong archive, wrong label, missing without fetch, valid existing label). The exact run JSON and log are committed, no original label bytes. This is independent reference-overlap verification, not reproducing inference.

## 3. Original training/cache replay (separate from evidence checks)

The archives' original `REPRODUCE-TRAINING.md` records the historical steps, not a command sequence to run in-place after extraction. For a new run, extract a copy into a disposable workspace and keep the original primary/validation archives immutable. Pin the original Python/Torch/MONAI/NumPy/nibabel packages listed in `evidence/requirements-lock.txt`; source data are acquired independently from the official public source with the recorded ETag and every original image/label digest checked.

The historical audit JSON is the strict final subset of the preceding recorded audit and context screens. Running `audit.py` directly on the finished evidence directory would overwrite that immutable file with a fresh audit record lacking the original subset proof, changing the original lock digest; `train.py` is expected to reject it. Likewise `lock_protocol.py` deliberately rejects existing results/runs/lock, and the original time cutoff is historical. Do not overwrite or bypass those checks. For cache reconstruction, compare every cache file against the saved per-file hashes in the immutable audit (use [locked-cache rehydration instructions](LOCKED-CACHE-RECOVERY.md)). The complete 63-case cache was actually rebuilt in a new directory from previously fetched official sources, with all 275/275 file hashes identical to the immutable audit, 228.24 seconds, no model inference; original archive/cache unchanged. A separate public read-only verifier checks the recorded cache proof. To check private original weight bytes and original-reference overlap together, the owner's separate original weight archive is needed; no weights bundled in the public repo. The public-only reference replay above does not require it. If retraining, a new deadline/protocol is a **new version** and must be recorded as such; preserve the original locked run and report differences rather than asserting bit-for-bit historical reproduction across hardware or versions.

The historical comment in audit.py about the documented repeated range being a uniform numeric offset was overbroad; the specific positive-control 001/275 used in the locked code is correct, while the later complete source audit confirms the general mapping is not guaranteed. No model/data result or source code in the locked archive was changed.

## Source-only linkage limitation

The later complete graph found four links between retained pilot IDs and earlier frozen-project data, even though no earlier exact evaluated/demo ID was reused. Two are pilot training cases with a counterpart in the wider prior 56 (035/384, 387/038); one is pilot internal test with a counterpart in prior 56 (420/110); another internal test has a counterpart in the prior demo (466/238). None is a link to the motivating fixed 12. No confirmed component crosses the retained pilot train/val/test split (or contains multiple retained pilot IDs), and no protocol or model decisions were changed from scores. However the project as a whole is not source-image independent; no claim of untouched patient/site test or clinical generalization. These post-hoc links are disclosed without excluding cases or rewriting the original endpoint.

Original sources and attribution: Medical Segmentation Decathlon Task01 BrainTumour/BraTS, CC BY-SA 4.0. Research only.
