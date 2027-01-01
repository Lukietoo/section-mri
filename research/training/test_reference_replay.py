import hashlib
from pathlib import Path
import tempfile
import unittest
from replay_reference_overlap import reference_bytes, evaluate


class ReplayTests(unittest.TestCase):
    def test_existing_digest(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"label.nii.gz"; data=b"example exact bytes";p.write_bytes(data)
            found,fetched=reference_bytes(p,hashlib.sha256(data).hexdigest(),{"length":len(data)},False)
            self.assertEqual(found,data);self.assertFalse(fetched)

    def test_tampered_label_rejected_without_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"label.nii.gz";p.write_bytes(b"altered")
            with self.assertRaisesRegex(ValueError,"digest mismatch"):
                reference_bytes(p,hashlib.sha256(b"correct").hexdigest(),{"length":7},True)
            self.assertEqual(p.read_bytes(),b"altered")

    def test_missing_without_explicit_fetch_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"missing.nii.gz"
            with self.assertRaisesRegex(ValueError,"Missing"):
                reference_bytes(p,"a"*64,{"length":1},False)
            self.assertFalse(p.exists())

    def test_bad_primary_archive_fails_before_any_fetch(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);p=d/"bad.zip";p.write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError,"Primary archive digest"):
                evaluate(p,d/"missing.zip",d/"labels",True)
            self.assertFalse((d/"labels").exists())


if __name__=="__main__":
    unittest.main()
