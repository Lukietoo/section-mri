"""Actual full proof and altered-record regressions, no public source bytes loaded."""
import pathlib,json,tempfile,unittest
from verify_cache_rehydrate_proof import verify
R=pathlib.Path(__file__).resolve().parent
PROOF=R/'full-cache-rehydrate-verification.json';PRIMARY=R/'primary-evidence.zip'
class ProofTests(unittest.TestCase):
    def test_actual_full63_all275(self):
        d=verify(PROOF,PRIMARY);self.assertEqual(d['case_count'],63);self.assertEqual(d['cache_file_digests_verified_against_original_archive'],275)
    def reject(self,mutate,msg):
        d=json.loads(PROOF.read_text());mutate(d)
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/'altered-proof.json';p.write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError,msg):verify(p,PRIMARY)
    def test_changed_cache_digest(self):
        self.reject(lambda d:d['cases'][0]['cache_sha256'].__setitem__('x.npy','0'*64),'Cache digest mismatch')
    def test_missing_case(self):
        self.reject(lambda d:d['cases'].pop(),'Wrong full case count')
    def test_frozen_audit_changed(self):
        self.reject(lambda d:d.__setitem__('frozen_audit_sha256','0'*64),'Frozen lock/audit digest mismatch')
    def test_unverified_duplicate_cleanup(self):
        self.reject(lambda d:d.__setitem__('derived_duplicate_removed',False),'Actual full rehydrate proof status incomplete')
if __name__=='__main__':unittest.main(verbosity=2)
