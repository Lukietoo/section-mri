"""Convert licensed MSD Task01 BRATS_075 MRI and expert mask to display-only RAS u8 data.

Run from the project directory with Python, numpy and nibabel. No network needed.
Originals required: BRATS_075.nii.gz and BRATS_075_seg.nii.gz (see README-SOURCE.md).
Optional --prediction packs a verified binary whole-tumor prediction in the same geometry
as a separate prediction.gz (never overwrites or relabels the reference data).
"""
from pathlib import Path
import argparse, gzip, hashlib, json
import nibabel as nib
import numpy as np
D=Path(__file__).resolve().parent
CASE='BRATS_075'
IMAGE_SHA='c7d9af18283a3e9b7c34c27d946f3fcc9e63190e07ab66bc3d1240aaa73281dc'
MASK_SHA='dc18b23c38afeee634548e6c6dfab9d6991d2b47476a1248e5a836f3350d278d'
MIRROR='https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/tree/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d/samples'
SOURCE='https://medicaldecathlon.com/'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def assert_scan():
    p=D/(CASE+'.nii.gz'); q=D/(CASE+'_seg.nii.gz'); assert sha(p)==IMAGE_SHA and sha(q)==MASK_SHA, 'Source files do not match pinned licensed case'
    im=nib.as_closest_canonical(nib.load(p)); ref=nib.as_closest_canonical(nib.load(q))
    assert im.shape==(240,240,155,4) and ref.shape==im.shape[:3]
    assert np.allclose(im.affine,ref.affine) and nib.aff2axcodes(im.affine)==('R','A','S')
    assert np.allclose(im.header.get_zooms()[:3], (1,1,1))
    assert np.allclose(im.affine,np.eye(4)), 'Unexpected geometry'
    img=np.asarray(im.dataobj,dtype=np.float32); seg=np.asarray(ref.dataobj)
    assert np.isfinite(img).all() and np.all(img>=0)
    assert set(np.unique(seg))=={0,1,2,3}
    m=seg>0
    assert m.sum()==126609
    return img,m,im

def write_gz(path, arrs):
    with path.open('wb') as handle, gzip.GzipFile(fileobj=handle,mode='wb',mtime=0,filename='',compresslevel=6) as out:
        for a in arrs: out.write(a.astype(np.uint8,copy=False).tobytes(order='F'))

def main():
    p=argparse.ArgumentParser();p.add_argument('--prediction',type=Path);args=p.parse_args()
    img,mask,im=assert_scan()
    # Crop only known empty background using union of all modalities & reference; preserve voxels, orientation, and 1mm spacing.
    support=np.argwhere((img!=0).any(axis=3)|mask)
    lo=np.maximum(0,np.min(support,axis=0)-6)
    hi=np.minimum(mask.shape,np.max(support,axis=0)+7)
    crop=tuple(slice(int(a),int(b)) for a,b in zip(lo,hi)); ref=mask[crop]
    assert ref.sum()==mask.sum()
    # Choose the annotated voxel nearest the center of the entire reference. Guarantees all three initial planes intersect it.
    pts=np.argwhere(ref); dist=np.sum((pts-pts.mean(axis=0))**2,axis=1); focus=pts[dist.argmin()]
    layers=[]; maxima=[]
    for i in range(4):
        a=img[crop+(i,)]; max_val=float(np.percentile(a[a>0],99.5)); assert max_val>0
        maxima.append(max_val);layers.append(np.rint(np.clip(a/max_val,0,1)*255).astype(np.uint8))
    layers.append(ref.astype(np.uint8))
    write_gz(D/'packed.gz',layers)
    metadata=dict(dims=list(map(int,ref.shape)),spacing=[1,1,1],focus=focus.tolist(),modalities=['FLAIR','T1','T1 + contrast','T2'],source=SOURCE,case=CASE,license='CC BY-SA 4.0',licenseUrl='https://creativecommons.org/licenses/by-sa/4.0/',mirror=MIRROR,attribution='Medical Segmentation Decathlon Task01 BrainTumour (BraTS 2016/2017), BRATS_075 (source training-set case). CC BY-SA 4.0. Simpson et al. (2019); Antonelli et al. (2022). Sample mirror: MohammadSakibHossain, pinned revision a2759f0.',creditNote='Whole annotated lesion (edema and enhancing/non-enhancing tumor) combined into one region. Display-only derivative, cropped and intensity-normalized. See README-SOURCE.md for changes, source URLs and licence.',cropOrigin=lo.tolist(),cropStop=hi.tolist(),orientation='RAS',normalizationMax=maxima,sourceShape=list(im.shape),referenceVoxelCount=int(ref.sum()),sourceSha256=dict(image=IMAGE_SHA,reference=MASK_SHA))
    (D/'data.json').write_text(json.dumps(metadata,indent=2)+'\n')
    if args.prediction:
        pred=nib.as_closest_canonical(nib.load(args.prediction)); assert pred.shape==mask.shape and np.allclose(pred.affine,im.affine),'Prediction geometry does not match source MRI'
        ar=np.asarray(pred.dataobj); assert set(np.unique(ar))<={0,1}, 'Expected binary prediction'
        pr=ar[crop]; assert pr.sum()==ar.sum(), 'Prediction extends beyond cropped viewport; refuse hidden voxels'
        write_gz(D/'prediction.gz',[pr]); print('Predicted voxels:',int(pr.sum()),'SHA (raw x-fastest bytes):',hashlib.sha256(pr.astype(np.uint8).tobytes(order='F')).hexdigest())
    # Confirm exact roundtrip serialization, including coordinate order and actual reference focus.
    raw=gzip.decompress((D/'packed.gz').read_bytes()); n=ref.size
    assert len(raw)==n*5; loaded=np.frombuffer(raw[-n:],np.uint8).reshape(ref.shape,order='F')
    assert np.array_equal(loaded,ref) and loaded[tuple(focus)]==1
    print('Display dims:',ref.shape,'crop:',lo.tolist(),hi.tolist(),'focus:',focus.tolist(),'ref voxels:',int(ref.sum()),'packed bytes:',(D/'packed.gz').stat().st_size)
if __name__=='__main__': main()
