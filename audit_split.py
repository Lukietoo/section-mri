"""Cross-check the pinned publisher's declared split against our exact model and voxel arrays.
This audits the published records, not the publisher's actual historic training process."""
import argparse, hashlib,json
from pathlib import Path
import nibabel as nib
import numpy as np
ROOT=Path(__file__).resolve().parent
COMMIT='7a98459a40b685b090cac86c9e011f90f14e2250'
CASES=('BRATS_075','BRATS_095','BRATS_156','BRATS_238')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit(inputs,records,output):
    split=json.loads((records/'audit-msd_split.json').read_text()); f=json.loads((records/'audit-msd_fingerprints.json').read_text())['cases']; model=json.loads((records/'audit-manifest.json').read_text());source=json.loads((ROOT/'evaluation-manifest.json').read_text())
    sets={k:set(split[k]) for k in ('train','val','test')}
    assert len(set.union(*sets.values()))==sum(map(len,sets.values()))==484
    assert model['models']['segresnet']['onnx_sha256']==source['model_sha256']==sha(inputs/'segresnet.onnx')
    result={'repo_commit':COMMIT,'publisher_records_sha256':{x:sha(records/x) for x in ['audit-msd_split.json','audit-msd_fingerprints.json','audit-manifest.json']},'model_digest_match':True,'split_counts':{k:len(v) for k,v in sets.items()},'sets_pairwise_disjoint':True,'cases':{}}
    for case in CASES:
        p=inputs/(case+'.nii.gz');assert sha(p)==source['sha256'][p.name]
        assert case in sets['test'] and case not in sets['train'] and case not in sets['val']
        x=nib.as_closest_canonical(nib.load(p)).get_fdata(dtype=np.float32)
        actual={name:hashlib.sha256(x[...,i].tobytes(order='C')).hexdigest() for i,name in enumerate(('t2f','t1n','t1c','t2w'))}
        assert f[case]['split']=='test'
        dup=[(k,seq) for k in sets['train']|sets['val'] for seq,h in actual.items() if f[k].get('scans',{}).get(seq)==h]
        result['cases'][case]={'test_manifest':True,'all_4_channel_voxel_fingerprints_match':actual==f[case]['scans'],'same_sequence_duplicates_in_train_or_val':sorted(dup)}
    assert all(v['all_4_channel_voxel_fingerprints_match'] and not v['same_sequence_duplicates_in_train_or_val'] for v in result['cases'].values())
    output.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('inputs',type=Path);p.add_argument('records',type=Path);p.add_argument('output',type=Path);a=p.parse_args();audit(a.inputs,a.records,a.output)
