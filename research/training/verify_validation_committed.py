"""Offline check for the predeclared optional validation-only diagnostic."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ARCHIVE = "bd3a923af82f349a3f33fb782d667c67174b3598a3b302d7f3f39e83d0059137"
RESULT = "a7464d43f5069cc0ee6dbdba0b18f116fcaa22c9be5a9b62355d3a049018b2f0"
CHECKER = "ea33e3d950b511b2e523540503ce68649eb09b3070d7c7cfb6e34797861774a6"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


with tempfile.TemporaryDirectory(prefix="section-validation-") as temp:
    d = Path(temp)
    archive = HERE/"validation-evidence.zip"
    require(sha(archive) == ARCHIVE, "Validation archive digest mismatch")
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None, "Validation ZIP corrupt")
        for name in z.namelist():
            require((d/name).resolve().is_relative_to(d.resolve()), "Invalid archive member")
        z.extractall(d)
    stage = d/"evidence"/"eval"/"validation_full"
    require(sha(stage/"results.json")==RESULT and sha(stage/"independent-endpoint-verification.json")==CHECKER,
            "Validation result/endpoint digest mismatch")
    subprocess.run([sys.executable, str(d/"verify_validation_endpoint.py")], check=True)
    require(sha(stage/"independent-endpoint-verification.json")==CHECKER, "Validation endpoint changed")
    r=json.loads((stage/"independent-endpoint-verification.json").read_text())
    require(r["rows"]==36 and r["case_count"]==9 and r["negative_cases"]==9,
            "Unexpected validation diagnostic")
    print("All 36 validation-only predictions and paired case bootstrap verified from stored evidence.")
