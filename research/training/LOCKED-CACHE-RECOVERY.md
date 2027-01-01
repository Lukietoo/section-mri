# Rehydrate the existing frozen research cache safely

The original experiment was completed under the fixed SHA-256 protocol and overnight deadline in the archived evidence. The final case audit is a strict-subset proof derived from the actual wider audit; rerunning the original audit script in place would create a new audit JSON digest and break the frozen lock even if all cache bytes were identical. This helper avoids that.

1. Restore the exact original source/evidence archive into a **fresh isolated workspace**. The four original trained model weights are separately available privately; do not commit them or ask a public verifier to load them.
2. Recreate the pinned Python 3.12 runtime (NumPy 2.2.6, nibabel 5.3.2, MONAI 1.5.1, Torch CPU 2.7.1; complete dependency lock in evidence). Retrieve the public source data via the original bounded official-archive fetch; verify the saved archive ETag, raw digests, canonical source fingerprints and source metadata. Do not download or upload private patient files.
3. Copy the repository file `research/training/rehydrate_locked_cache.py` into the root of the disposable archive extraction (beside its original `audit.py`), then regenerate into a **new** directory:

~~~sh
python rehydrate_locked_cache.py --destination cache-rebuilt
~~~

For a fast actual two-case check:

~~~sh
python rehydrate_locked_cache.py --destination cache-check --case BRATS_443 --case BRATS_342
~~~

The helper reconstructs normalized MRI, binary reference, crop/padding metadata, and (train cases only) tumor/non-tumor sampler indices using the original preprocessing code. Every regenerated cache file is checked against the archived frozen audit SHA-256. It refuses excluded IDs, existing destinations, and paths inside the original cache, evidence, raw data, source, or environment. It never writes the original protocol or final audit. A partial/failed attempt is not a complete cache; inspect or discard only the new destination.

Only a successful **all 63** case result represents the complete original cache. In the fresh isolated workspace, and only if the expected cache directory does not already exist, the verified complete rebuilt cache may be moved into that location. Do not overwrite another run's cache.

The original deadline has expired; changing the deadline or rerunning training means a **distinct versioned research run**, not an edit to the frozen protocol or new independent test on previously reported case IDs. Keep original weights private and original protocol/evidence immutable. A new experimental run must preregister a new protocol and respect source/subject grouping and prior exposure; do not call the same held-out cases untouched or independently patient-validated. The repo also provides label-only replay of existing saved predictions and offline evidence verifiers, which do not require MRI intensity data or model weights.

Actual recovery test: BRATS_443 training and BRATS_342 held-out public source images/labels were individually regenerated in a disposable directory; the exact archived cache-file digests matched (5 and 3 files respectively), frozen protocol/audit remained byte-identical, no test sampler indices were created, and invalid case, changed digest, existing destination and protected-evidence destination negative tests rejected. Tests were on existing verified public source bytes only; no training or inference was run.

## Complete 63-case direct recovery proof (actual Jan 1, 2027)

After the initial two-case safety test, rebuilt the **entire final 63-case** cache from the exact already acquired official public source bytes in a new disposable directory. All **275/275** frozen cache-file SHA-256 hashes matched the original audit, across 43 training, 9 validation, 11 internal test case IDs. Actual rebuild took 228.240 seconds. The verified duplicate consumed 3,902,110,637 bytes and was removed only after recording and validating every digest; the original cache (4,465,070,026 bytes) and original locked protocol, audit, subset gate, and source metadata hashes remained unchanged. Disk space restored. No model weights loaded, no inference or retraining.

This was an actual direct rebuild from pinned previously fetched source bytes, not a claim of freshly downloading all source MRI. Every case/file digest is stored in full-cache-rehydrate-verification.json (SHA-256 57ba1485f1416d7e627427af6127bf82e75ab6a4c92df9e57c13040a9b15ab55); actual progress log is full-cache-rehydrate.log.

Offline check from the repository’s research/training directory (no raw MRI/cache files required):
~~~sh
python verify_cache_rehydrate_proof.py full-cache-rehydrate-verification.json primary-evidence.zip
~~~
The read-only proof checker compared all 63 case IDs/275 file SHA values and immutable lock/audit records against the original primary archive. Actual proof passed; changed cache digest, missing case, altered audit hash and false cleanup status reject (5/5 regression tests). This checks the recorded proof; the actual full physical rebuild was performed separately. Original model weights remain private. A changed deadline or model run must be a distinct new prospectively versioned experiment, not an edit to the historical lock.
