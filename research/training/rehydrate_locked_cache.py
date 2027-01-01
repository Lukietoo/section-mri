"""Rebuild the exact frozen MRI cache from pinned public sources without touching locked evidence.

First restore the complete research source/evidence archive into an isolated checkout and run
fetch.py to recover original public MRI + reference bytes. This command writes only a NEW
cache directory, validates every regenerated file against the frozen final audit, and leaves
evidence/data-audit.json and locked-protocol.json byte-identical. Once fully verified, a user
can move this new directory into the expected cache/ location in that isolated checkout.
No model load, prediction, inference, or retraining.
"""
import argparse,json,pathlib,sys
import audit
ROOT=pathlib.Path(__file__).resolve().parent;E=ROOT/'evidence'
def verify_cache_row(observed,expected):
    if observed!=expected:raise ValueError('Rehydrated cache bytes do not match the locked audit')
def rebuild(destination,cases=None):
    pfile=E/'locked-protocol.json';afile=E/'data-audit.json';p=json.loads(pfile.read_text());a=json.loads(afile.read_text())
    locksha=audit.sha(pfile);auditsha=audit.sha(afile)
    if p['audit_sha256']!=auditsha or a['status']!='pass' or p['partition_ids']!=a['partition_ids'] or p['partition_ids']!=audit.SPLITS:raise ValueError('Frozen case audit/protocol mismatch')
    frozen={x['case']:x for x in a['records']};allcases=sum(p['partition_ids'].values(),[])
    selected=list(cases or allcases)
    if len(selected)!=len(set(selected)) or not set(selected)<=set(allcases):raise ValueError('Only the exact final locked case IDs may be rehydrated')
    dest=pathlib.Path(destination).resolve()
    protected=(ROOT/'cache',ROOT/'evidence',ROOT/'source',ROOT/'data',ROOT/'.venv')
    if dest.exists() or dest==ROOT or any(dest==q or dest.is_relative_to(q) for q in protected):
        raise ValueError('Choose a new non-existing cache destination outside frozen evidence, source, data and original cache')
    raw=json.loads((E/'raw-digests.json').read_text());records=json.loads((ROOT/'source/audit-msd_fingerprints.json').read_text())['cases']
    dest.mkdir(parents=True)
    orig=audit.CACHE;audit.CACHE=dest
    results=[]
    try:
        for case in selected:
            row,_=audit.process(case,raw,records,True,patch=p['patch'])
            expected=frozen[case]
            verify_cache_row(row['cache_sha256'],expected['cache_sha256'])
            for n,h in expected['cache_sha256'].items():
                if audit.sha(dest/case/n)!=h:raise ValueError(f'Cache file digest mismatch: {case}/{n}')
            if row['canonical_channel_fingerprints']!=expected['canonical_channel_fingerprints'] or row['reference_outside_crop_voxels']!=expected['reference_outside_crop_voxels']:raise ValueError('Rehydrated source geometry/reference mismatch')
            results.append({'case':case,'files':len(expected['cache_sha256']),'cache_digests_match':True,'cache_sha256':row['cache_sha256']})
    finally:
        audit.CACHE=orig
    if audit.sha(pfile)!=locksha or audit.sha(afile)!=auditsha:raise RuntimeError('Locked evidence unexpectedly changed')
    return {'status':'all_selected_cache_bytes_verified','case_count':len(selected),'complete_final_cohort':len(selected)==len(allcases),'locked_protocol_sha256':locksha,'frozen_audit_sha256':auditsha,'frozen_files_unchanged':True,'destination':str(dest),'cases':results}
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--destination',required=True,type=pathlib.Path);a.add_argument('--case',action='append');args=a.parse_args()
    print(json.dumps(rebuild(args.destination,args.case),indent=2))
