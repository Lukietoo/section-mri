"""Recalculate all 168 archived prediction overlaps against pinned public reference labels.

Default: verify labels already supplied in --labels-dir. With explicit --fetch, download
only the twenty official MSD reference-label members (not images, weights, or full tar).
Archives are read-only. No inference or clinical claim; independent overlap arithmetic.
"""
import argparse
import hashlib
import itertools
import json
import math
from io import BytesIO
from pathlib import Path
import time
import urllib.request
import zipfile
import nibabel as nib
import numpy as np

PRIMARY_SHA="1026204edcfe6192ca35729995181828ab3138792289008050f1acf5bbdb88b4"
VALIDATION_SHA="bd3a923af82f349a3f33fb782d667c67174b3598a3b302d7f3f39e83d0059137"
LOCK_SHA="5b491866fc8b7d053e99716ba69f62efe6b2e28e039bc869932a16b46a475ed1"
URL="https://msd-for-monai.s3-us-west-2.amazonaws.com/Task01_BrainTumour.tar"
ETAG='"dfd1b5a5df62dadb48cad3d347148c70-907"'
SIZE=7608266240


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read_json(z,name):
    return json.loads(z.read(name))


def reference_bytes(path, expected, span, fetch):
    if path.exists():
        data=path.read_bytes()
        require(sha(data)==expected and len(data)==span["length"], f"Existing reference digest mismatch: {path.name}")
        return data, False
    require(fetch,f"Missing {path.name}; provide the original label or authorize the explicit --fetch option.")
    offset,n=span["offset"],span["length"]
    require(0<=offset<SIZE and 0<n<=min(32*1024*1024,SIZE-offset),"Invalid pinned archive range")
    end=offset+n-1
    for attempt in range(3):
        try:
            req=urllib.request.Request(URL,headers={"Range":f"bytes={offset}-{end}","If-Match":ETAG,"Accept-Encoding":"identity"})
            with urllib.request.urlopen(req,timeout=30) as response:
                require(response.geturl()==URL and response.status==206 and response.headers.get("Content-Range")==f"bytes {offset}-{end}/{SIZE}" and response.headers.get("ETag")==ETAG,"Unexpected source ETag/response range")
                data=response.read(n+1)
            break
        except (OSError,TimeoutError):
            if attempt==2:raise
            time.sleep(2**attempt)
    require(len(data)==n and data[:2]==b"\x1f\x8b" and sha(data)==expected,f"Pinned reference digest mismatch: {path.name}")
    temp=path.with_suffix(".part")
    temp.write_bytes(data);temp.replace(path)
    return data,True


def evaluate(primary, validation, labels, fetch=False):
    require(sha(primary.read_bytes())==PRIMARY_SHA,"Primary archive digest mismatch")
    require(sha(validation.read_bytes())==VALIDATION_SHA,"Validation archive digest mismatch")
    labels.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(primary) as a,zipfile.ZipFile(validation) as b:
        require(sha(a.read("evidence/locked-protocol.json"))==LOCK_SHA and sha(b.read("evidence/locked-protocol.json"))==LOCK_SHA,"Locked protocol mismatch")
        p=read_json(a,"evidence/locked-protocol.json")
        plan=read_json(a,"source/extended-evaluation-plan.json");index=read_json(a,"evidence/tar-index.json")
        require((plan["official_archive_url"],plan["official_archive_etag"],plan["official_archive_bytes"],index["etag"])==(URL,ETAG,SIZE,ETAG),"Source archive identity mismatch")
        audit=read_json(a,"evidence/data-audit.json");digests=read_json(a,"evidence/raw-digests.json")
        require(sha(a.read("evidence/data-audit.json"))==p["audit_sha256"],"Locked source audit digest mismatch")
        records={r["case"]:r for r in audit["records"]}
        refs={}; source_records=[]
        wanted=p["partition_ids"]["test"]+p["partition_ids"]["validation"]
        require(len(wanted)==len(set(wanted))==20,"Wrong reference cohort")
        for case in wanted:
            name=f"{case}_seg.nii.gz";member=f"Task01_BrainTumour/labelsTr/{case}.nii.gz"
            path=labels/name;expected=records[case]["label_sha256"]
            require(digests[name]==expected,"Source label digest disagreement")
            data,downloaded=reference_bytes(path,expected,index["members"][member],fetch)
            im=nib.as_closest_canonical(nib.load(path)); values=np.asanyarray(im.dataobj)
            require(tuple(im.shape)==tuple(records[case]["shape"][:3]) and nib.aff2axcodes(im.affine)==("R","A","S") and np.allclose(im.affine,records[case]["affine"],atol=1e-5) and np.allclose(im.header.get_zooms()[:3],records[case]["spacing"],atol=1e-5),"Canonical reference geometry mismatch")
            require(set(np.unique(values))<={0,1,2,3} and np.any(values>0),"Invalid source annotation")
            refs[case]=values>0
            source_records.append({"case":case,"label_sha256":sha(data),"bytes":len(data),"downloaded":downloaded})
            print(f"Verified public reference {case} ({len(data)} bytes, {'fetched' if downloaded else 'existing'})",flush=True)
        out={}
        for stage,z,expect_n in (("primary",a,132),("validation_full",b,36)):
            spec=p["evaluation_stages"][stage];ids=p["partition_ids"][spec["partition"]]
            expected=set(itertools.product(ids,spec["seeds"],["complete","dropout"],spec["conditions"]))
            prefix=f"evidence/eval/{stage}/"
            obj=read_json(z,prefix+"results.json")
            require(len(expected)==expect_n==len(obj["rows"])==obj["complete_count"],"Incomplete evaluation")
            seen=set();max_error=0
            for row in obj["rows"]:
                case=row["case"];key=(case,row["seed"],row["arm"],row["condition"])
                require(key not in seen and key in expected and row["status"]=="complete","Duplicate/unexpected prediction")
                seen.add(key)
                packed=z.read(prefix+row["mask_file"])
                require(sha(packed)==row["mask_sha256"],"Prediction file digest mismatch")
                with np.load(BytesIO(packed),allow_pickle=False) as d:
                    shape=tuple(map(int,d["shape"]));geometry=tuple(map(int,d["source_geometry"]));box=np.asarray(d["box"]);raw=d["packed"]
                    require(len(shape)==3 and box.shape==(3,2) and geometry==refs[case].shape and all(0<=lo<hi<=n and hi-lo==s for (lo,hi),n,s in zip(box,geometry,shape)),"Prediction crop geometry mismatch")
                    n=math.prod(shape)
                    require(raw.dtype==np.uint8 and raw.ndim==1 and raw.size==(n+7)//8,"Invalid packed prediction length")
                    mask=np.unpackbits(raw,count=n).reshape(shape).astype(bool)
                ref=refs[case];cropped=ref[tuple(slice(int(lo),int(hi)) for lo,hi in box)]
                pc,rc,tp=int(mask.sum()),int(ref.sum()),int((mask&cropped).sum())
                require((pc,rc,tp)==tuple(row[k] for k in ("prediction_voxels","reference_voxels","overlap_voxels")),"Archived overlap counts differ from source reference")
                delta=abs(2*tp/(pc+rc)-row["dice"]);require(delta<=1e-12,"Dice differs")
                max_error=max(max_error,delta)
            require(seen==expected,"Missing predictions")
            out[stage]={"predictions_verified":len(seen),"max_absolute_dice_error":max_error}
        return {"status":"all_saved_prediction_overlaps_replayed","protocol_sha256":LOCK_SHA,
                "reference_cases":len(source_records),"reference_bytes":sum(x["bytes"] for x in source_records),
                "newly_fetched_count":sum(x["downloaded"] for x in source_records),
                "sources":source_records,"stages":out,"scope":"Raw public reference versus saved derived masks; no model weights/inference or clinical validation."}


if __name__=="__main__":
    here=Path(__file__).resolve().parent
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--primary",type=Path,default=here/"primary-evidence.zip")
    ap.add_argument("--validation",type=Path,default=here/"validation-evidence.zip")
    ap.add_argument("--labels-dir",type=Path,required=True)
    ap.add_argument("--fetch",action="store_true")
    ap.add_argument("--out",type=Path)
    args=ap.parse_args()
    result=evaluate(args.primary,args.validation,args.labels_dir,args.fetch)
    if args.out:
        args.out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="sources"},indent=2))
