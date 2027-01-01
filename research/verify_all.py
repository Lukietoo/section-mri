"""Run all committed numerical evidence checks with one command, offline.

Uses existing verified archives; no MRI download, model inference, weights,
diagnostic claim or browser preview. Actual browser tests are separate.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT/"research"
WIDE = RESEARCH/"wide-audit"
TRAIN = RESEARCH/"training"


def run(*args):
    subprocess.run([sys.executable, *map(str,args)], cwd=ROOT, check=True)


def unpack(path, dest):
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None or any(not (dest/name).resolve().is_relative_to(dest.resolve()) for name in z.namelist()):
            raise ValueError(f"Invalid archive {path.name}")
        z.extractall(dest)


def main():
    try:
        import numpy  # noqa: F401
    except ImportError:
        raise SystemExit("Install the verifier dependency: python -m pip install numpy==2.3.5")
    run(RESEARCH/"verify_evidence.py")
    run(WIDE/"verify_committed.py")
    run(TRAIN/"verify_committed.py")
    run(TRAIN/"verify_validation_committed.py")
    run(TRAIN/"verify_matched_training_provenance.py", TRAIN/"primary-evidence.zip")
    run(TRAIN/"verify_matched_training_provenance.py", TRAIN/"validation-evidence.zip", "--base", TRAIN/"primary-evidence.zip")
    run(TRAIN/"verify_matched_surface_offline.py", TRAIN/"surface-evidence.zip", TRAIN/"primary-evidence.zip", "--validation", TRAIN/"validation-evidence.zip")
    run(TRAIN/"verify_cache_rehydrate_proof.py", TRAIN/"full-cache-rehydrate-verification.json", TRAIN/"primary-evidence.zip")
    with tempfile.TemporaryDirectory(prefix="section-all-verify-") as td:
        td=Path(td);wide=td/"audit";primary=td/"primary"
        unpack(WIDE/"source-audit-evidence.zip",wide)
        unpack(TRAIN/"primary-evidence.zip",primary)
        record=(TRAIN/"fresh-labels-replay.json").read_bytes()
        if hashlib.sha256(record).hexdigest()!="e75ebc3f145cd2ee990ccbb54f3f610f73b7006f98a1187213fabbcf530149c8":
            raise ValueError("Recorded clean-room raw reference replay digest differs")
        proof=json.loads(record)
        raw=json.loads((primary/"evidence"/"raw-digests.json").read_text())
        lock=json.loads((primary/"evidence"/"locked-protocol.json").read_text())
        wanted=set(lock["partition_ids"]["test"]+lock["partition_ids"]["validation"])
        sources=proof["sources"]
        if not (proof["status"]=="all_saved_prediction_overlaps_replayed" and proof["reference_cases"]==proof["newly_fetched_count"]==len(sources)==len(wanted)==20 and {r["case"] for r in sources}==wanted and all(r["downloaded"] and r["label_sha256"]==raw[r["case"]+"_seg.nii.gz"] for r in sources) and proof["stages"]=={"primary":{"predictions_verified":132,"max_absolute_dice_error":0},"validation_full":{"predictions_verified":36,"max_absolute_dice_error":0}}):
            raise ValueError("Stored clean-room reference replay record differs from locked evidence")
        output=td/"grouped.json"
        run(WIDE/"grouped"/"build_grouped_manifest.py",RESEARCH,wide/"evidence"/"component-map.json",primary/"evidence"/"locked-protocol.json",output)
        if output.read_bytes()!=(WIDE/"grouped"/"grouped-manifest.json").read_bytes():
            raise ValueError("Grouped source manifest differs")
        output=td/"prior-links.json"
        run(TRAIN/"check_prior_source_links.py",wide/"evidence"/"component-map.json",RESEARCH/"extended-evaluation-plan.json",primary/"evidence"/"locked-protocol.json",output)
        if output.read_bytes()!=(TRAIN/"cross-project-source-links.json").read_bytes():
            raise ValueError("Cross-project source link record differs")
        script=primary/"posthoc_prior_link_sensitivity.py"
        script.write_bytes((TRAIN/"posthoc_prior_link_sensitivity.py").read_bytes())
        output=td/"prior-sensitivity.json"
        run(script,TRAIN/"cross-project-source-links.json",output)
        if output.read_bytes()!=(TRAIN/"posthoc-prior-link-sensitivity.json").read_bytes():
            raise ValueError("Post-hoc prior-link sensitivity differs")
        script=primary/"posthoc_relative_gap.py"
        script.write_bytes((TRAIN/"posthoc_relative_gap.py").read_bytes())
        output=td/"interpretation.json"
        run(script,"--output",output)
        if output.read_bytes()!=(TRAIN/"posthoc-interpretation.json").read_bytes():
            raise ValueError("Post-hoc relative gap output differs")
    print("All committed numerical evidence checks passed. This is offline consistency and provenance, not an independent rerun or clinical validation.")


if __name__=="__main__":
    main()
