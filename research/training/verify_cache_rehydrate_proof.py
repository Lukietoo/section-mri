"""Read-only consistency verification of a full 63-case cache rehydrate proof.
Usage: python verify_cache_rehydrate_proof.py PROOF.json PRIMARY-EVIDENCE.zip
No actual source MRI or cache files needed: compares recorded rebuilt cache SHA values and
immutable evidence digests against the original archive, not a repeat of physical rebuilding.
"""
import argparse,hashlib,json,pathlib,zipfile
def need(v,msg):
    if not v:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(proof,archive):
    r=json.loads(pathlib.Path(proof).read_bytes())
    with zipfile.ZipFile(archive) as z:
        lockraw=z.read('evidence/locked-protocol.json');auditraw=z.read('evidence/data-audit.json');p=json.loads(lockraw);a=json.loads(auditraw)
        need(sha(lockraw)==r['locked_protocol_sha256'] and sha(auditraw)==p['audit_sha256']==r['frozen_audit_sha256'],'Frozen lock/audit digest mismatch')
        need(r['status']=='full63_locked_cache_rehydrate_verified' and r['complete_final_cohort'] and r['frozen_files_unchanged'] and r['derived_duplicate_removed'] and r['no_model_inference'],'Actual full rehydrate proof status incomplete')
        need(all(sha(z.read('evidence/'+n))==digest for n,digest in r['frozen_evidence_hashes_before_and_after'].items()),'Recorded immutable evidence digest mismatch')
        ids=sum(p['partition_ids'].values(),[]);expected={x['case']:x['cache_sha256'] for x in a['records'] if x['case'] in ids}
        need(len(ids)==63 and len(expected)==r['case_count']==len(r['cases'])==63,'Wrong full case count')
        observed={}
        for row in r['cases']:
            c=row['case'];need(c not in observed and c in expected and row['cache_digests_match'],'Duplicate or unverified case in full proof')
            need(row['cache_sha256']==expected[c] and row['files']==len(expected[c]),f'Cache digest mismatch: {c}');observed[c]=row['cache_sha256']
        need(observed==expected and sum(map(len,observed.values()))==r['exact_cache_file_digests_verified']==275,'Full cache-file digest grid mismatch')
        return {'status':'recorded_full_cache_rehydrate_proof_consistent','case_count':63,'cache_file_digests_verified_against_original_archive':275,'locked_protocol_sha256':r['locked_protocol_sha256'],'frozen_audit_sha256':r['frozen_audit_sha256'],'scope':'Offline recorded digest consistency only; actual full public source cache rebuild performed separately. No raw MRI/labels/weights loaded here.'}
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('proof');a.add_argument('primary_archive');p=a.parse_args();print(json.dumps(verify(p.proof,p.primary_archive),indent=2))
