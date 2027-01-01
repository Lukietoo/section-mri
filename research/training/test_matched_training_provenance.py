"""Actual public archive positive and coherent-metadata tamper regression tests."""
import hashlib,json,os,pathlib,tempfile,unittest,zipfile
from verify_matched_training_provenance import verify
ROOT=pathlib.Path(__file__).resolve().parent
def artifact(env,*names):
    if os.environ.get(env):return pathlib.Path(os.environ[env])
    return next((ROOT/n for n in names if (ROOT/n).exists()),None)
PRIMARY=artifact('SECTION_PRIMARY_EVIDENCE','primary-evidence.zip','Section-MRI-Matched-Training-Primary-Evidence.zip')
VALIDATION=artifact('SECTION_VALIDATION_EVIDENCE','validation-evidence.zip')
FINAL=artifact('SECTION_FINAL_EVIDENCE','Section-MRI-Matched-Training-Final-Verified-Evidence.zip')
def h(b):return hashlib.sha256(b).hexdigest()
def pack(p,o):return (json.dumps(o,indent=2)+'\n').encode()
def copy_with(src,dst,updates):
    with zipfile.ZipFile(src) as a,zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED) as b:
        for n in a.namelist():b.writestr(n,updates[n] if n in updates else a.read(n))
def schedule_updates(mutator):
    with zipfile.ZipFile(PRIMARY) as z:
        sn='evidence/runs/17-schedule.json';s=json.loads(z.read(sn));mutator(s);raw=pack(sn,s);digest=h(raw);updates={sn:raw}
        for n in ['evidence/runs/17-initial-state.json','evidence/runs/17-complete/complete.json','evidence/runs/17-dropout/complete.json']:
            d=json.loads(z.read(n));d['schedule_sha256']=digest;updates[n]=pack(n,d)
    return updates
class ProvenanceTests(unittest.TestCase):
    def test_actual_primary(self):
        d=verify(PRIMARY);self.assertEqual(d['total_fixed_training_steps'],1100);self.assertEqual(d['stages'],[{'stage':'primary','matched_weight_references_verified':132}])
    def test_actual_complete_evidence(self):
        if FINAL:
            d=verify(FINAL);self.assertEqual(d['total_fixed_training_steps'],1100);self.assertEqual(d['stages'][1],{'stage':'validation_full','matched_weight_references_verified':36})
        else:
            self.assertIsNotNone(VALIDATION,'Provide actual validation-only or final evidence archive')
            a=verify(PRIMARY);b=verify(VALIDATION,PRIMARY);self.assertEqual(a['total_fixed_training_steps'],b['total_fixed_training_steps'])
            self.assertEqual(sum(r['matched_weight_references_verified'] for q in [a,b] for r in q['stages']),168)
    def test_validation_only_fallback_to_primary(self):
        if VALIDATION:
            d=verify(VALIDATION,PRIMARY);self.assertEqual(d['stages'],[{'stage':'validation_full','matched_weight_references_verified':36}])
        else:
            self.assertIsNotNone(FINAL,'Provide actual validation-only or final evidence archive')
            with tempfile.TemporaryDirectory() as t:
                p=pathlib.Path(t)/'validation-only.zip'
                with zipfile.ZipFile(FINAL) as a,zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as b:
                    for n in a.namelist():
                        if n.startswith('evidence/eval/validation_full/'):b.writestr(n,a.read(n))
                d=verify(p,PRIMARY);self.assertEqual(d['stages'],[{'stage':'validation_full','matched_weight_references_verified':36}])
    def reject(self,updates,msg):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/'altered.zip';copy_with(PRIMARY,p,updates)
            with self.assertRaisesRegex(ValueError,msg):verify(p)
    def test_wrong_evaluation_weight_reference_rejected(self):
        n='evidence/eval/primary/results.json'
        with zipfile.ZipFile(PRIMARY) as z:d=json.loads(z.read(n))
        d['rows'][0]['weights_sha256']='0'*64
        self.reject({n:pack(n,d)},'Evaluation weight reference mismatch')
    def test_changed_modality_rng_with_rehashed_schedule_rejected(self):
        def mod(s):s[0]['missing_channel']=0 if s[0]['missing_channel'] is None else None
        self.reject(schedule_updates(mod),'Independent modality-drop RNG mismatch')
    def test_heldout_case_with_rehashed_schedule_rejected(self):
        def mod(s):s[0]['case']='BRATS_342'
        self.reject(schedule_updates(mod),'Schedule case order mismatch or held-out case')
    def test_patch_origin_with_rehashed_schedule_rejected(self):
        def mod(s):s[0]['origin'][0]+=1
        self.reject(schedule_updates(mod),'Patch origin disagrees')
    def test_mismatched_initialization_rejected(self):
        n='evidence/runs/17-dropout/complete.json'
        with zipfile.ZipFile(PRIMARY) as z:d=json.loads(z.read(n))
        d['initial_state_sha256']='0'*64
        self.reject({n:pack(n,d)},'Paired arms do not reference identical initialization')
    def test_short_training_log_rejected(self):
        n='evidence/runs/17-complete/training-log.json'
        with zipfile.ZipFile(PRIMARY) as z:d=json.loads(z.read(n))
        self.reject({n:pack(n,d[:-1])},'Training loss log has missing')
if __name__=='__main__':unittest.main(verbosity=2)
