"""Save a small reproducible checkpoint, without redistributing original MRIs."""
import argparse,json,pathlib,zipfile,hashlib
ROOT=pathlib.Path(__file__).resolve().parent
def main(dest):
 r=json.loads((ROOT/'extended-output/extended-evaluation.json').read_text())
 files=['extended-evaluation-plan.json','fetch_extended_cases.py','evaluate_extended.py','summarize_extended.py','run_prediction.py','evaluate_samples.py','audit-msd_split.json','audit-msd_fingerprints.json','extended-input/tar-index-progress.json','extended-input/official-case-digests.json','checkpoint_full.py']
 # Store snapshot result exactly as loaded; the running process may atomically advance JSON.
 with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
  for f in files:z.write(ROOT/f,f)
  z.writestr('extended-output/extended-evaluation.json',json.dumps(r,indent=2)+'\n')
  for case in r['cases']:
   name=case['case']
   if case['status']=='complete':
    pred=ROOT/'extended-output'/f'{name}_pred.nii.gz'; assert hashlib.sha256(pred.read_bytes()).hexdigest()==case['pred_sha256']
    for f in (f'{name}_pred.nii.gz',f'{name}.log'):z.write(ROOT/'extended-output'/f,'extended-output/'+f)
   else:
    f=ROOT/'extended-output'/f'{name}.error.log'
    if f.exists():z.write(f,'extended-output/'+f.name)
 print('Complete',r['complete_count'],'Expected',r['expected_count'],'Mean',r['mean_dice'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('output',type=pathlib.Path);a=p.parse_args();main(a.output)
