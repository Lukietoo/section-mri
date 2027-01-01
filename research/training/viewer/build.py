"""Build the fixed trained-pilot viewer only from complete locked actual evaluation evidence."""
import argparse,base64,gzip,hashlib,json
from pathlib import Path
import nibabel as nib
import numpy as np

HERE=Path(__file__).resolve().parent
CASE="BRATS_342"
SEED=17
PROTOCOL_SHA="5b491866fc8b7d053e99716ba69f62efe6b2e28e039bc869932a16b46a475ed1"
COND=("full","flair_zero","t1ce_zero")
ARMS=("complete","dropout")
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def read_source(file,expected):
    require(sha(file)==expected,f"Source checksum mismatch: {file.name}")
    return nib.as_closest_canonical(nib.load(file))
def load_mask(path,row,ref):
    require(sha(path)==row["mask_sha256"],"Prediction mask checksum mismatch")
    with np.load(path,allow_pickle=False) as a:
        shape=tuple(int(x) for x in a["shape"])
        box=np.asarray(a["box"]);geo=tuple(int(x) for x in a["source_geometry"])
        require(len(shape)==3 and box.shape==(3,2) and geo==ref.shape,"Prediction spatial geometry mismatch")
        require(all(0<=lo<hi<=n and hi-lo==s for (lo,hi),s,n in zip(box,shape,ref.shape)),"Invalid crop bounds")
        size=int(np.prod(shape));packed=a["packed"]
        require(packed.dtype==np.uint8 and packed.ndim==1 and packed.size==(size+7)//8,"Invalid packed mask length")
        decoded=np.unpackbits(packed,count=size).reshape(shape).astype(bool)
    mask=np.zeros(ref.shape,bool);mask[tuple(slice(int(lo),int(hi)) for lo,hi in box)]=decoded
    c,r,tp=int(mask.sum()),int(ref.sum()),int((mask&ref).sum())
    require((c,r,tp)==tuple(row[k] for k in ("prediction_voxels","reference_voxels","overlap_voxels")),"Recorded full-mask counts mismatch")
    require(abs(2*tp/(c+r)-row["dice"])<1e-12,"Recorded full-volume Dice mismatch")
    return mask
def jscript(key,value):
    s=json.dumps(value,separators=(",",":")).replace("<","\\u003c")
    return f'<script id="{key}" type="application/json">{s}</script>'
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("training_root",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args();root=a.training_root
    locked_path=root/"evidence/locked-protocol.json";require(sha(locked_path)==PROTOCOL_SHA,"Unexpected locked protocol")
    locked=json.loads(locked_path.read_text())
    require(locked["partition_ids"]["test"][0]==CASE and locked["seeds"][0]==SEED,"Fixed case/seed mismatch")
    d=root/"evidence/eval/primary";results=json.loads((d/"results.json").read_text())
    meta=results["metadata"]
    require(meta["protocol_sha256"]==PROTOCOL_SHA and meta["stage"]=="primary" and meta["case_ids"]==locked["partition_ids"]["test"] and meta["seeds"]==locked["seeds"] and meta["conditions"]==list(COND),"Primary metadata mismatch")
    expected={(case,seed,arm,cond) for case in meta["case_ids"] for seed in meta["seeds"] for arm in ARMS for cond in COND}
    rows={(r["case"],r["seed"],r["arm"],r["condition"]):r for r in results["rows"]}
    require(len(expected)==meta["expected_count"]==results["complete_count"]==len(rows)==len(results["rows"])==132 and set(rows)==expected,"Incomplete primary result")
    require(all(r["status"]=="complete" for r in rows.values()),"Incomplete model results")
    digests=json.loads((root/"evidence/raw-digests.json").read_text())
    image_name=f"{CASE}.nii.gz";label_name=f"{CASE}_seg.nii.gz"
    im=read_source(root/"data"/image_name,digests[image_name]);lab=read_source(root/"data"/label_name,digests[label_name])
    require(im.shape==(240,240,155,4) and lab.shape==im.shape[:3] and nib.aff2axcodes(im.affine)==("R","A","S") and np.allclose(im.affine,lab.affine),"Unexpected image geometry")
    img=im.get_fdata(dtype=np.float32);require(np.isfinite(img).all(),"Nonfinite source")
    label=np.asarray(lab.dataobj);require(set(np.unique(label))<={0,1,2,3},"Invalid label values");ref=label>0
    records=[rows[CASE,SEED,arm,cond] for cond in COND for arm in ARMS]
    masks=[load_mask(d/r["mask_file"],r,ref) for r in records]
    for r in records:
        m=json.loads((root/"evidence/runs"/f"{SEED}-{r['arm']}"/"complete.json").read_text())
        require(m["weights_sha256"]==r["weights_sha256"] and m["protocol_sha256"]==PROTOCOL_SHA,"Weight provenance mismatch")
    support=np.argwhere(np.any(img!=0,axis=3)|ref|np.logical_or.reduce(masks))
    lo=np.maximum(0,support.min(axis=0)-6);hi=np.minimum(ref.shape,support.max(axis=0)+7)
    crop=tuple(slice(int(x),int(y)) for x,y in zip(lo,hi))
    layers=[]
    for k in range(4):
        x=img[crop+(k,)];v=x[x>0];require(v.size>0,"Degenerate display sequence")
        layers.append(np.rint(np.clip(x/np.percentile(v,99.5),0,1)*255).astype(np.uint8))
    for m in (ref,*masks):
        layer=m[crop].astype(np.uint8);require(int(layer.sum())==int(m.sum()),"Display crop hides mask voxels");layers.append(layer)
    pts=np.argwhere(layers[5]);focus=pts[np.argmin(np.sum((pts-pts.mean(axis=0))**2,axis=1))] if len(pts) else np.array(layers[5].shape)//2
    raw=b"".join(x.tobytes(order="F") for x in layers)
    m={"case":CASE,"dims":list(layers[0].shape),"spacing":[float(x) for x in im.header.get_zooms()[:3]],"focus":focus.tolist(),"modalities":["FLAIR","T1","T1 + contrast","T2"],"scores":[r["dice"] for r in records],"maskVoxelCounts":[int(x.sum()) for x in layers[4:]],"maskSourceSha256":[r["mask_sha256"] for r in records],"protocolSha256":PROTOCOL_SHA,"sha256":hashlib.sha256(raw).hexdigest(),"cropOrigin":lo.tolist(),"cropStop":hi.tolist(),"attribution":"Medical Segmentation Decathlon Task01 BrainTumour (BraTS 2016/2017), BRATS_342, CC BY-SA 4.0. Section matched pilot, seed17.","creditNote":"De-identified public research MRI display derivatives and recorded pilot masks; no clinical use or user-supplied patient data."}
    encoded=base64.b64encode(gzip.compress(raw,mtime=0,compresslevel=6)).decode()
    chunks=jscript("catalog",[CASE])+jscript("meta-0",m)+f'<script id="payload-0" type="application/octet-stream">{encoded}</script>'
    marker='<script id="meta" type="application/json">__META__</script><script id="payload" type="application/octet-stream">__PAYLOAD__</script>'
    template=(HERE/"template.html").read_text();require(template.count(marker)==1,"Invalid template")
    a.output.write_text(template.replace(marker,chunks))
    print("Fixed illustration built from complete 132-row evidence, verified masks and source.")
if __name__=="__main__":main()
