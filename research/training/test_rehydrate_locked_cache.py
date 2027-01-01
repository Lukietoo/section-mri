"""Actual official source cache rehydration for one training and one held-out case."""
import importlib.util,pathlib,tempfile,unittest,json
# audit.py and the raw scans only exist in a restored evidence checkout; see LOCKED-CACHE-RECOVERY.md.
if importlib.util.find_spec('audit') is None:raise unittest.SkipTest('needs a restored evidence checkout (LOCKED-CACHE-RECOVERY.md)')
from rehydrate_locked_cache import rebuild,verify_cache_row,ROOT
class RecoveryTest(unittest.TestCase):
    def test_actual_training_and_heldout_cache_bytes(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            dest=pathlib.Path(tmp)/'rebuilt'
            r=rebuild(dest,['BRATS_443','BRATS_342'])
            self.assertEqual(r['case_count'],2);self.assertFalse(r['complete_final_cohort']);self.assertTrue(r['frozen_files_unchanged'])
            self.assertEqual([x['case'] for x in r['cases']],['BRATS_443','BRATS_342'])
            self.assertEqual([x['files'] for x in r['cases']],[5,3])
            self.assertTrue(all(x['cache_digests_match'] for x in r['cases']))
            self.assertTrue((dest/'BRATS_443'/'fg.npy').exists())
            self.assertFalse((dest/'BRATS_342'/'fg.npy').exists())
            print('ACTUAL CACHE DIGEST PROOF',json.dumps({k:v for k,v in r.items() if k!='destination'},sort_keys=True),flush=True)
    def test_wrong_case_does_not_write(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            dest=pathlib.Path(tmp)/'rebuilt'
            with self.assertRaisesRegex(ValueError,'exact final locked case IDs'):rebuild(dest,['BRATS_439'])
            self.assertFalse(dest.exists())
    def test_frozen_evidence_destination_rejected(self):
        dest=ROOT/'evidence'/'rehydrate-test-blocked'
        self.assertFalse(dest.exists())
        with self.assertRaisesRegex(ValueError,'outside frozen evidence'):rebuild(dest,['BRATS_443'])
        self.assertFalse(dest.exists())
    def test_existing_destination_rejected(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            dest=pathlib.Path(tmp)
            with self.assertRaisesRegex(ValueError,'new non-existing cache destination'):rebuild(dest,['BRATS_443'])
            self.assertEqual(list(dest.iterdir()),[])
    def test_changed_digest_rejected(self):
        with self.assertRaisesRegex(ValueError,'locked audit'):verify_cache_row({'x.npy':'changed'},{'x.npy':'original'})
if __name__=='__main__':unittest.main(verbosity=2)
