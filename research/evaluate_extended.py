"""Run the same pinned SegResNet threshold on a fixed non-demo subset.
Official MSD inputs acquired by fetch_extended_cases.py. No case substitutions."""
import argparse, contextlib, hashlib,json,pathlib,platform,traceback
import nibabel as nib
import numpy as np
# Set the documented full 1DS telemetry opt-out before runtime initialization.
import os
os.environ["ORT_DISABLE_TELEMETRY"] = "1"
import onnxruntime as ort
ort.disable_telemetry_events()
from run_prediction import run,EXPECTED_SHA
from evaluate_samples import metrics

ROOT=pathlib.Path(__file__).resolve().parent
PLAN=json.loads((ROOT/'extended-evaluation-plan.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,o):tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(o,indent=2)+'\n');tmp.replace(p)
def evaluate(inputs,model,records,out):
    assert sha(model)==EXPECTED_SHA
    assert sha(records/'audit-msd_split.json')=='5e6e8798a31ba50e52b1cb60159eb569db8cb8db0542ec27f59518084c6681b3'
    assert sha(records/'audit-msd_fingerprints.json')=='9cf13b8183a3d320783870431bee53e6e608a5566584aaf017786a6ca73ec019'
    split=json.loads((records/'audit-msd_split.json').read_text());finger=json.loads((records/'audit-msd_fingerprints.json').read_text())['cases']
    d=json.loads((inputs/'official-case-digests.json').read_text())
    selected=PLAN['selected_cases']
    assert set(selected).issubset(split['test']) and not set(selected)&(set(split['train'])|set(split['val']))
    assert len(selected)==len(set(selected)) and len(selected) in (12,56) and not set(selected)&(set(PLAN['excluded_demo_cases'])|set(PLAN['excluded_known_duplicate_test_ids']))
    out.mkdir(parents=True,exist_ok=True);result_path=out/'extended-evaluation.json'
    result=json.loads(result_path.read_text()) if result_path.exists() else {'scope':PLAN['selection'],'plan_sha256':sha(ROOT/'extended-evaluation-plan.json'),'model_sha256':EXPECTED_SHA,'archive_etag':PLAN['official_archive_etag'],'python':platform.python_version(),'numpy':np.__version__,'nibabel':nib.__version__,'onnxruntime':ort.__version__,'cases':[]}
    assert result['plan_sha256']==sha(ROOT/'extended-evaluation-plan.json') and result['model_sha256']==EXPECTED_SHA
    for case in selected:
        img=inputs/f'{case}.nii.gz';ref=inputs/f'{case}_seg.nii.gz';pred=out/f'{case}_pred.nii.gz'
        if any(r['case']==case and r['status']=='complete' for r in result['cases']):
            prior=next(r for r in result['cases'] if r['case']==case and r['status']=='complete')
            assert sha(pred)==prior['pred_sha256'] and sha(img)==prior['image_sha256'] and sha(ref)==prior['reference_sha256']
            continue
        row={'case':case}
        try:
            assert sha(img)==d[img.name] and sha(ref)==d[ref.name]
            src=nib.load(img);assert src.shape==(240,240,155,4) and nib.aff2axcodes(src.affine)==('R','A','S')
            x=nib.as_closest_canonical(src).get_fdata(dtype=np.float32)
            actual={name:hashlib.sha256(x[...,i].tobytes(order='C')).hexdigest() for i,name in enumerate(('t2f','t1n','t1c','t2w'))}
            assert actual==finger[case]['scans'] and finger[case]['split']=='test'
            assert not any(finger[k]['scans'].get(seq)==h for k in split['train']+split['val'] for seq,h in actual.items())
            del x
            with (out/f'{case}.log').open('w') as log,contextlib.redirect_stdout(log):run(img,model,pred)
            p,r=nib.load(pred),nib.load(ref)
            assert p.shape==r.shape==src.shape[:3] and np.allclose(src.affine,p.affine) and np.allclose(src.affine,r.affine)
            pv,rv=np.asarray(p.dataobj),np.asarray(r.dataobj)
            assert set(np.unique(pv))<={0,1} and set(np.unique(rv))<={0,1,2,3} and (rv>0).any()
            row.update(metrics(pv>0,rv>0));row.update(status='complete',image_sha256=sha(img),reference_sha256=sha(ref),pred_sha256=sha(pred),canonical_4_channel_fingerprints_match=True,no_exact_same_sequence_fingerprints_train_val=True)
        except Exception as e:
            row.update(status='failed',error=f'{type(e).__name__}: {e}');(out/f'{case}.error.log').write_text(traceback.format_exc())
        result['cases']=[r for r in result['cases'] if r['case']!=case]+[row]
        rows=[r for r in result['cases'] if r['status']=='complete']
        result['expected_count']=len(selected);result['complete_count']=len(rows)
        result['mean_dice']=float(np.mean([r['dice'] for r in rows])) if len(rows)==len(selected) else None
        dump(result_path,result);print(json.dumps(row),flush=True)
    if result['complete_count']!=len(selected):raise SystemExit(1)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('inputs',type=pathlib.Path);p.add_argument('model',type=pathlib.Path);p.add_argument('publisher_records',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();evaluate(a.inputs,a.model,a.publisher_records,a.out)
