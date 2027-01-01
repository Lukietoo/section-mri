"""Offline verification of the committed full-dataset audit and reanalysis.

Checks source-archive hashes, stored threshold/reference arithmetic, and exact
reproduction of the descriptive tables. Does not download or inspect raw images,
rerun inference, independently regenerate sparse signatures or prove patient identity.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
EXPECTED_ARCHIVES = {
    "source-audit-evidence.zip": "197f70ab6f37567d6acd79f1dc5393de34dcfb28fdefead0368abe97b16ad518",
    "reanalysis-evidence.zip": "a1de1a120cb78c958bd8e0e034e5cd6831b93ca5a6a57a11977a259f61382f74",
}


def require(check, message):
    if not check:
        raise ValueError(message)


def unpack(archive, dest):
    require(hashlib.sha256(archive.read_bytes()).hexdigest() == EXPECTED_ARCHIVES[archive.name],
            f"Archive digest mismatch: {archive.name}")
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None, f"Corrupt archive: {archive.name}")
        for name in z.namelist():
            target = (dest / name).resolve()
            require(target.is_relative_to(dest.resolve()), f"Invalid member path: {name}")
        z.extractall(dest)


def read(path):
    return json.loads(path.read_text())


def run():
    with tempfile.TemporaryDirectory(prefix="section-audit-") as d:
        d = Path(d)
        wide, reanalysis, rebuilt = d/"wide", d/"reanalysis", d/"rebuilt"
        unpack(HERE/"source-audit-evidence.zip", wide)
        unpack(HERE/"reanalysis-evidence.zip", reanalysis)
        subprocess.run([sys.executable, str(wide/"verify_evidence.py")], check=True)
        v = read(wide/"evidence"/"verification.json")
        expected = {
            "status": "complete_stage_evidence_consistency_verified",
            "indexed_members_checked": 968,
            "screen_records_verified": 484,
            "candidate_flags_verified": 333,
            "image_pair_threshold_calculations_verified": 333,
            "near_identical_pairs_verified": 114,
            "cross_partition_near_identical_pairs_verified": 48,
            "reference_pair_dice_calculations_verified": 333,
        }
        require(all(v[k] == value for k, value in expected.items()), "Incomplete or mismatched source audit")
        subprocess.run([sys.executable, "-m", "unittest", "-v", "test_reanalyze.py"], cwd=reanalysis, check=True)
        subprocess.run([sys.executable, str(reanalysis/"reanalyze_linkage.py"), str(HERE.parent),
                        str(wide), str(rebuilt)], check=True, stdout=subprocess.DEVNULL)
        for name in ("linkage-by-case.csv", "linkage-summary.json"):
            expected_bytes = (HERE/name).read_bytes()
            require(expected_bytes == (reanalysis/"output"/name).read_bytes() == (rebuilt/name).read_bytes(),
                    f"Reanalysis differs from committed output: {name}")
        require((HERE/"pilot-component-crosscheck.json").read_bytes()
                == (reanalysis/"output"/"pilot-component-crosscheck.json").read_bytes(), "Pilot crosscheck evidence differs")
        print("Complete 484-scan audit and both exact linkage outputs verified.")


if __name__ == "__main__":
    run()
