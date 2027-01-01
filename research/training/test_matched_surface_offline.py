"""Actual archive and coherent-metadata tamper regression tests, no labels or models."""
import hashlib,json,pathlib,tempfile,unittest,zipfile
from verify_matched_surface_offline import verify
R=pathlib.Path(__file__).resolve().parent
SUR=R/'surface-evidence.zip'
PRI=R/'primary-evidence.zip'
VAL=R/'validation-evidence.zip'
BASE='evidence/matched_surface/'
def h(b):return hashlib.sha256(b).hexdigest()
def pack(o):return (json.dumps(o,indent=2)+'\n').encode()
def copy(src,dst,updates):
    with zipfile.ZipFile(src) as a,zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED) as b:
        for n in a.namelist():b.writestr(n,updates[n] if n in updates else a.read(n))
def altered_result(mutator):
    with zipfile.ZipFile(SUR) as z:
        o=json.loads(z.read(BASE+'results.json'));mutator(o);data=pack(o)
        v=json.loads(z.read(BASE+'independent-verification.json'));v['analysis_result_sha256']=h(data)
    # Coherently change stored result SHA in verification document; provenance/grid/arithmetic checks,
    # not merely the archive manifest, must still reject the tampered payload.
    return {BASE+'results.json':data,BASE+'independent-verification.json':pack(v)}
class OfflineSurfaceTests(unittest.TestCase):
    def test_actual_all168(self):
        d=verify(SUR,PRI,VAL);self.assertEqual(d['rows'],168);self.assertEqual([x['rows'] for x in d['stages']],[132,36])
    def test_primary_plus_validation_only(self):
        with tempfile.TemporaryDirectory() as t:
            q=pathlib.Path(t)/'validation-evidence.zip'
            with zipfile.ZipFile(VAL) as a,zipfile.ZipFile(q,'w',zipfile.ZIP_DEFLATED) as b:
                for n in a.namelist():
                    if n.startswith('evidence/eval/validation_full/'):b.writestr(n,a.read(n))
            self.assertEqual(verify(SUR,PRI,q)['rows'],168)
    def reject(self,updates,msg):
        with tempfile.TemporaryDirectory() as t:
            q=pathlib.Path(t)/'altered-surface.zip';copy(SUR,q,updates)
            with self.assertRaisesRegex(ValueError,msg):verify(q,PRI,VAL)
    def test_changed_counts_with_rehashed_result_rejected(self):
        def mod(o):o['rows'][0]['reference_voxels']+=1
        self.reject(altered_result(mod),'Original exact count/Dice mismatch')
    def test_changed_paired_summary_with_rehashed_result_rejected(self):
        def mod(o):o['summaries']['primary']['condition_pairs']['full']['hd95_mm']['paired_delta_mm']+=1
        self.reject(altered_result(mod),'Stored paired boundary arithmetic mismatch')
    def test_duplicate_row_with_rehashed_result_rejected(self):
        def mod(o):o['rows'][-1]=o['rows'][0]
        self.reject(altered_result(mod),'Duplicate boundary row')
    def test_changed_legacy_method_rejected(self):
        n='legacy_surface_metrics_reference.py'
        with zipfile.ZipFile(SUR) as z:b=z.read(n)+b'\n# mutated method source\n'
        self.reject({n:b},'Exact surface method/code digest mismatch')
    def test_changed_source_mask_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            q=pathlib.Path(t)/'altered-primary.zip'
            with zipfile.ZipFile(PRI) as z:
                o=json.loads(z.read('evidence/eval/primary/results.json'));n='evidence/eval/primary/'+o['rows'][0]['mask_file'];b=bytearray(z.read(n));b[10]^=1
            copy(PRI,q,{n:bytes(b)})
            with self.assertRaisesRegex(ValueError,'Exact prediction/reference provenance mismatch'):verify(SUR,q,VAL)
if __name__=='__main__':unittest.main(verbosity=2)
