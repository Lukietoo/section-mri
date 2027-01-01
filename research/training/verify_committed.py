"""Offline check of committed matched-training evidence (not raw inference)."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
EXPECTED = {
    "zip": "1026204edcfe6192ca35729995181828ab3138792289008050f1acf5bbdb88b4",
    "results": "9b0470dcb2c047a7d093492b8e9a7e0533198eca6ff316bf09a4fe653f077b85",
    "endpoint": "69d1a785e70348e42a43927b511ccf91904f203d516a0c05aa3fefa55501420e",
    "viewer_data": "0c67d23a50577e9be4768495a84b1d3f196bdb47ade7ef2a7c12f71afb239548",
}
SLOT = ('<script id="meta" type="application/json">__META__</script>'
        '<script id="payload" type="application/octet-stream">__PAYLOAD__</script>')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def require(check, message):
    if not check:
        raise ValueError(message)


def run():
    archive = HERE/"primary-evidence.zip"
    viewer = ROOT/"Section-MRI-Trained-Pilot.html"
    require(sha(archive) == EXPECTED["zip"], "Training evidence digest mismatch")
    # The page must be exactly the committed template around the pinned scan, masks and scores.
    # Interface edits only need a rebuilt page; any change to the embedded evidence still fails.
    before, after = (HERE/"viewer/template.html").read_text().split(SLOT)
    page = viewer.read_text()
    require(page.startswith(before) and page.endswith(after), "Trained viewer differs from its template")
    embedded = page[len(before):len(page)-len(after)]
    require(hashlib.sha256(embedded.encode()).hexdigest() == EXPECTED["viewer_data"], "Trained viewer data mismatch")
    with tempfile.TemporaryDirectory(prefix="section-primary-") as td:
        td = Path(td)
        with zipfile.ZipFile(archive) as z:
            require(z.testzip() is None, "Archive CRC mismatch")
            for name in z.namelist():
                require((td/name).resolve().is_relative_to(td.resolve()), "Invalid archive member")
            z.extractall(td)
        stage = td/"evidence"/"eval"/"primary"
        require(sha(stage/"results.json") == EXPECTED["results"], "Result digest mismatch")
        require(sha(stage/"independent-endpoint-verification.json") == EXPECTED["endpoint"], "Endpoint digest mismatch")
        # This independent script rechecks all 132 packed prediction file hashes, recorded
        # integer Dice arithmetic, complete paired grid, paired endpoint and bootstrap.
        # Original reference labels and trained weights are intentionally absent in CI.
        subprocess.run([sys.executable, str(td/"verify_endpoint.py")], check=True)
        require(sha(stage/"independent-endpoint-verification.json") == EXPECTED["endpoint"],
                "Recomputed endpoint differs from exact committed evidence")
        result = json.loads((stage/"results.json").read_text())
        endpoint = json.loads((stage/"independent-endpoint-verification.json").read_text())
        require(endpoint["rows"]==132 and not endpoint["directional_criterion"], "Unexpected endpoint result")
        # Crosscheck the preselected six embedded display prediction source digests and scores.
        source = { (r["case"],r["seed"],r["arm"],r["condition"]): r for r in result["rows"] }
        m = json.loads(re.search(r'id="meta-0"[^>]*>([^<]+)</script>', viewer.read_text()).group(1))
        rows = [source["BRATS_342",17,a,c] for c in ("full","flair_zero","t1ce_zero") for a in ("complete","dropout")]
        require(m["case"]=="BRATS_342" and m["maskSourceSha256"]==[r["mask_sha256"] for r in rows]
                and m["scores"]==[r["dice"] for r in rows], "Viewer/source mismatch")
        print("Verified complete primary evidence and six fixed viewer predictions; no new inference.")


if __name__ == "__main__":
    run()
