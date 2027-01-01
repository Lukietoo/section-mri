"""Illustrate an excluded scale-shifted near-duplicate pair (public MSD research data)."""
import argparse
import hashlib
import json
from pathlib import Path
import nibabel as nib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

IDS=("BRATS_439","BRATS_162")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path)
    p.add_argument("digests",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    digests=json.loads(a.digests.read_text())
    volumes=[]
    for case in IDS:
        image=a.data/f"{case}.nii.gz"
        label=a.data/f"{case}_seg.nii.gz"
        for f in (image,label):
            if hashlib.sha256(f.read_bytes()).hexdigest()!=digests[f.name]:
                raise ValueError(f"Source digest mismatch: {f.name}")
        im=nib.as_closest_canonical(nib.load(image));seg=nib.as_closest_canonical(nib.load(label))
        if im.shape!=(240,240,155,4) or seg.shape!=im.shape[:3] or not np.allclose(im.affine,seg.affine):
            raise ValueError("Unexpected source geometry")
        flair=np.asarray(im.dataobj[...,0],dtype=np.float32)
        ref=np.asarray(seg.dataobj)>0
        volumes.append((flair,ref,im.affine))
    (x,m,ax),(y,n,ay)=volumes
    if not np.allclose(ax,ay) or not np.array_equal(x>0,y>0):
        raise ValueError("Images are not registered on the same support")
    # One illustrative axial slice = maximum annotation disagreement. No outcomes are used.
    z=int(np.argmax(np.count_nonzero(m^n,axis=(0,1))))
    support=x[:,:,z]>0
    where=np.argwhere(support)
    lo=np.maximum(0,where.min(axis=0)-8);hi=np.minimum(support.shape,where.max(axis=0)+9)
    crop=(slice(lo[0],hi[0]),slice(lo[1],hi[1]),z)
    # Display each original scan using its own positive percentile because
    # the question is about intensity-scale-invariant image identity.
    display=lambda v: np.clip(v[crop]/np.percentile(v[v>0],99.5),0,1).T[::-1,::-1]
    mx=m[crop].T[::-1,::-1];ny=n[crop].T[::-1,::-1]
    img=display(x)
    colors={"Both":(0.65,0.72,0.68),"BRATS_439 only":(1.0,0.58,0.18),"BRATS_162 only":(0.15,0.67,0.95)}
    rgb=np.repeat(img[...,None],3,axis=2)
    for region,name in ((mx&ny,"Both"),(mx&~ny,"BRATS_439 only"),(ny&~mx,"BRATS_162 only")):
        rgb[region]=.38*rgb[region]+.62*np.array(colors[name])
    fig,axs=plt.subplots(1,3,figsize=(11.3,4.4),facecolor="white")
    fig.suptitle("Near-identical scans crossed the provisional train/test split",fontsize=15,fontweight="semibold",y=.965)
    for axis,title,panel in zip(axs,[f"{IDS[0]} · provisional train",f"{IDS[1]} · provisional test","Reference annotation difference"],[img,display(y),rgb]):
        axis.imshow(panel,cmap="gray",vmin=0,vmax=1,interpolation="nearest")
        axis.set_title(title,fontsize=11,pad=9)
        axis.axis("off")
    dice=2*np.count_nonzero(m&n)/(np.count_nonzero(m)+np.count_nonzero(n))
    corr=np.corrcoef(x[x>0].astype(np.float64),y[y>0].astype(np.float64))[0,1]
    fig.legend(handles=[Patch(facecolor=c,label=l) for l,c in colors.items()],loc="lower center",bbox_to_anchor=(.5,.105),ncol=3,frameon=False,fontsize=9)
    fig.text(.5,.065,f"Axial slice {z+1}/155 · full-foreground FLAIR Pearson r = {corr:.8f} · whole-reference Dice = {dice:.4f}",ha="center",fontsize=9)
    fig.text(.5,.03,"MSD Task01 BrainTumour, BraTS 2016/2017 · Display-normalized, illustrative slice · CC BY-SA 4.0 · Research only",ha="center",fontsize=8,color="#4b5563")
    fig.subplots_adjust(left=.025,right=.975,wspace=.08,top=.85,bottom=.19)
    fig.savefig(a.output,dpi=180,facecolor="white")
    print(f"slice {z+1}; FLAIR Pearson {corr:.12f}; whole reference Dice {dice:.12f}")


if __name__=="__main__":
    main()
