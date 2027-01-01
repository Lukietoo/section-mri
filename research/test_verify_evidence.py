import json
from pathlib import Path
import shutil
import tempfile
import unittest

from verify_evidence import validate_counts, unique_index, validate_reference_evidence, script_text


class EvidenceChecks(unittest.TestCase):
    def test_duplicate_rejected(self):
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            unique_index([{"case":"a"},{"case":"a"}],lambda r:r["case"],{"a"})
    def test_missing_rejected(self):
        with self.assertRaisesRegex(ValueError,"missing"):
            unique_index([{"case":"a"}],lambda r:r["case"],{"a","b"})
    def test_inconsistent_dice_rejected(self):
        row={"predicted_voxels":5,"reference_voxels":5,"intersection_voxels":4,"false_positive_voxels":1,"false_negative_voxels":1,"dice":.8}
        validate_counts(row)
        row["dice"]=.95
        with self.assertRaisesRegex(ValueError,"Dice"):
            validate_counts(row)
    def test_duplicate_html_metadata_rejected(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            script_text('<script id="catalog">[]</script><script id="catalog">[]</script>',"catalog")
    def test_actual_baseline_with_removed_case_rejected_even_if_metadata_changed(self):
        root=Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as d:
            dst=Path(d)
            for rel in ("evaluation-manifest.json","research/extended-evaluation-plan.json","research/audit-msd_split.json","research/extended-input/official-case-digests.json","research/extended-output/extended-evaluation.json"):
                target=dst/rel
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(root/rel,target)
            target=dst/"research/extended-output/extended-evaluation.json"
            data=json.loads(target.read_text())
            data["cases"].pop()
            data["complete_count"]=data["expected_count"]=55
            target.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,"missing"):
                validate_reference_evidence(dst)

if __name__=="__main__":
    unittest.main()
