"""Negative checks for the offline evidence gate."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import verify_committed as v


class EvidenceGateTests(unittest.TestCase):
    def test_modified_archive_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            name = "source-audit-evidence.zip"
            data = (v.HERE/name).read_bytes()
            (d/name).write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                v.unpack(d/name, d/"out")

    def test_modified_reanalysis_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            research = Path(td)/"research"
            here = research/"wide-audit"
            here.mkdir(parents=True)
            for n in ("source-audit-evidence.zip", "reanalysis-evidence.zip",
                      "linkage-by-case.csv", "pilot-component-crosscheck.json"):
                (here/n).symlink_to(v.HERE/n)
            for n in ("extended-output", "robustness", "extended-evaluation-plan.json", "audit-msd_split.json"):
                (research/n).symlink_to(v.HERE.parent/n)
            (here/"linkage-summary.json").write_text("{}\n")
            with patch.object(v, "HERE", here):
                with self.assertRaisesRegex(ValueError, "Reanalysis differs"):
                    v.run()


if __name__ == "__main__":
    unittest.main()
