#!/usr/bin/env python3
"""Pack an independently generated whole-tumour mask in the existing display grid."""
import gzip
import hashlib
import json
from pathlib import Path
import nibabel as nib
import numpy as np

root=Path(__file__).resolve().parent
meta=json.loads((root/"data.json").read_text())
scan=nib.load(root/"BRATS_075.nii.gz")
pred=nib.load(root/"prediction.nii.gz")
reference=nib.load(root/"BRATS_075_seg.nii.gz")
assert pred.shape==scan.shape[:3]==reference.shape
assert np.allclose(scan.affine,pred.affine) and np.allclose(reference.affine,pred.affine)
assert nib.aff2axcodes(pred.affine)==tuple(meta["orientation"])
p=np.asanyarray(pred.dataobj)
assert set(np.unique(p)) == {0,1}
q=np.asanyarray(reference.dataobj)>0
crop=tuple(slice(a,b) for a,b in zip(meta["cropOrigin"],meta["cropStop"]))
cropped=p[crop]
assert list(cropped.shape)==meta["dims"]
assert cropped.sum()==p.sum()
packed=gzip.decompress((root/"packed.gz").read_bytes())
assert np.array_equal(np.frombuffer(packed[-cropped.size:],np.uint8).reshape(cropped.shape,order="F"),q[crop])
encoded=cropped.astype(np.uint8).tobytes(order="F")
with (root/"predicted-mask.gz").open("wb") as f,gzip.GzipFile(fileobj=f,mode='wb',mtime=0,filename='') as z:
    z.write(encoded)
assert gzip.decompress((root/"predicted-mask.gz").read_bytes())==encoded
res={"sourcePackedSha256":hashlib.sha256(packed).hexdigest(),
     "predictionSha256":hashlib.sha256(encoded).hexdigest(),
     "modelSha256":"5304a90200c56e269d4f072f26da43a03cf24c138c8b74a466263a2d7a8971d7",
     "note":"Whole-tumour SegResNet prediction, independently computed on this sample using the publicly released pretrained model by Mohammad Sakib Hossain (CC BY-SA 4.0). This is a single-scan research demonstration, not a diagnostic result or validated accuracy estimate.",
     "predictionVoxelCount":int(p.sum()),"referenceVoxelCount":int(q.sum()),
     "intersectionVoxelCount":int((p.astype(bool)&q).sum()),
     "caseDice":float(2*(p.astype(bool)&q).sum()/(p.sum()+q.sum()))}
(root/"prediction.json").write_text(json.dumps(res,indent=2)+'\n')
print(json.dumps(res,indent=2))
