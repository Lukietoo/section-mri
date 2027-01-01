"""Build one offline four-study research viewer from verified inference outputs.
No clinical or patient upload workflow; every original byte digest is pinned."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import nibabel as nib
import numpy as np

ROOT=Path(__file__).resolve().parent
MODS=['FLAIR','T1','T1 + contrast','T2']
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def safejson(data): return json.dumps(data,separators=(',',':')).replace('<','\\u003c')
def payload(inputs, predictions, case, manifest, row):
    scan=inputs/f'{case}.nii.gz'; reference=inputs/f'{case}_seg.nii.gz'; predicted=predictions/f'{case}_pred.nii.gz'
    for p,h in [(scan,manifest['sha256'][scan.name]),(reference,manifest['sha256'][reference.name]),(predicted,row['pred_sha256'])]:
        if sha(p)!=h: raise ValueError(f'Unexpected bytes: {p.name}')
    i,r,p=[nib.as_closest_canonical(nib.load(f)) for f in (scan,reference,predicted)]
    assert i.shape==(240,240,155,4) and r.shape==p.shape==i.shape[:3]
    assert nib.aff2axcodes(i.affine)==('R','A','S') and np.allclose(i.affine,r.affine) and np.allclose(i.affine,p.affine)
    assert np.allclose(i.header.get_zooms()[:3],[1,1,1])
    img=i.get_fdata(dtype=np.float32); raw_ref=np.asarray(r.dataobj); raw_pred=np.asarray(p.dataobj)
    assert np.isfinite(img).all() and (img>=0).all()
    assert set(np.unique(raw_ref))<={0,1,2,3} and set(np.unique(raw_pred))<={0,1}
    ref=raw_ref>0; pred=raw_pred>0
    assert int(ref.sum())==row['reference_voxels'] and int(pred.sum())==row['predicted_voxels']
    all_fg=np.argwhere((img!=0).any(axis=3)|ref|pred)
    lo=np.maximum(0,all_fg.min(axis=0)-6);hi=np.minimum(ref.shape,all_fg.max(axis=0)+7)
    crop=tuple(slice(int(a),int(b)) for a,b in zip(lo,hi)); ref=ref[crop];pred=pred[crop]
    assert int(ref.sum())==row['reference_voxels'] and int(pred.sum())==row['predicted_voxels']
    pts=np.argwhere(pred)
    # No reference-guided focus. In the event of an empty prediction, use the center.
    focus=(pts[np.argmin(np.sum((pts-pts.mean(axis=0))**2,axis=1))] if len(pts) else np.array(ref.shape)//2).tolist()
    layers=[]; maxima=[]
    for seq in range(4):
        x=img[crop+(seq,)];hi_val=float(np.percentile(x[x>0],99.5));assert hi_val>0
        layers.append(np.rint(np.clip(x/hi_val,0,1)*255).astype(np.uint8));maxima.append(hi_val)
    layers.extend([ref.astype(np.uint8),pred.astype(np.uint8)]);raw=b''.join(x.tobytes(order='F') for x in layers)
    encoded=gzip.compress(raw,mtime=0,compresslevel=6)
    n=ref.size;assert len(raw)==6*n
    for a,j in [(ref,4),(pred,5)]:assert np.array_equal(np.frombuffer(raw[j*n:(j+1)*n],np.uint8).reshape(a.shape,order='F')>0,a)
    m=dict(dims=list(ref.shape),spacing=[1,1,1],focus=focus,modalities=MODS,case=case,orientation='RAS',cropOrigin=lo.tolist(),cropStop=hi.tolist(),normalizationMax=maxima,referenceVoxelCount=int(ref.sum()),sourceSha256=dict(image=sha(scan),reference=sha(reference)),sha256=hashlib.sha256(raw).hexdigest(),attribution=f'Medical Segmentation Decathlon Task01 BrainTumour (BraTS 2016/2017), {case}. Sample mirror: MohammadSakibHossain, pinned revision a2759f0. CC BY-SA 4.0.',creditNote='Display-only derivative, crop preserves all reference and predicted voxels; normalized for display. Initial focus is a predicted voxel (or center for empty output).',prediction={'note':'Whole-tumour mask from actual separately run pretrained SegResNet. Blue model prediction, amber dataset annotation. Publisher-curated research examples, not diagnostic or external validation. CC BY-SA 4.0.', 'predictionVoxelCount':int(pred.sum()),'referenceVoxelCount':int(ref.sum()),'caseDice':row['dice'],'modelSha256':manifest['model_sha256']})
    return m,base64.b64encode(encoded).decode()
def build(inputs,predictions,output):
    manifest=json.loads((ROOT/'evaluation-manifest.json').read_text()); results=json.loads((predictions/'evaluation.json').read_text())
    assert results['complete_count']==results['expected_count']==4
    ids=[r['case'] for r in results['cases']]; chunks=[f'<script id="catalog" type="application/json">{safejson(ids)}</script>']
    for i,row in enumerate(results['cases']):
        meta,b64=payload(inputs,predictions,row['case'],manifest,row)
        chunks.extend([f'<script id="meta-{i}" type="application/json">{safejson(meta)}</script>',f'<script id="payload-{i}" type="application/octet-stream">{b64}</script>'])
        print(row['case'],meta['dims'],meta['focus'],len(b64),flush=True)
    template=(ROOT/'viewer.template.html').read_text()
    old='<script id="meta" type="application/json">__META__</script><script id="payload" type="application/octet-stream">__PAYLOAD__</script>'
    assert old in template
    output.write_text(template.replace(old,''.join(chunks)))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('inputs',type=Path);p.add_argument('predictions',type=Path);p.add_argument('output',type=Path);a=p.parse_args();build(a.inputs,a.predictions,a.output)
