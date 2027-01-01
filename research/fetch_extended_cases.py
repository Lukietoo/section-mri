"""Fetch only fixed image/label pairs directly from the official MSD tar.
Walk validated ustar headers with small bounded HTTP Range requests; skip member
bodies unless they belong to the fixed target list. No full archive download."""
import argparse, hashlib, json, pathlib, tarfile, time
import requests

ROOT=pathlib.Path(__file__).resolve().parent
PLAN=json.loads((ROOT/'extended-evaluation-plan.json').read_text())
URL=PLAN['official_archive_url']; SIZE=PLAN['official_archive_bytes']; ETAG=PLAN['official_archive_etag']
TARGETS={f'Task01_BrainTumour/{folder}/{case}.nii.gz' for case in PLAN['selected_cases'] for folder in ('imagesTr','labelsTr')}

def save(path,obj):
    temp=path.with_suffix('.tmp');temp.write_text(json.dumps(obj,indent=2)+'\n');temp.replace(path)

def get(session,offset,length):
    assert 0<=offset<SIZE and 0<length<=SIZE-offset
    end=offset+length-1
    # Stream and verify status/range before consuming; a server ignoring Range
    # must not cause a 7.6 GB accidental transfer.
    with session.get(URL,headers={'Range':f'bytes={offset}-{end}','If-Match':ETAG,'Accept-Encoding':'identity'},timeout=(10,45),stream=True) as r:
        if r.status_code!=206 or r.headers.get('Content-Range')!=f'bytes {offset}-{end}/{SIZE}' or r.headers.get('ETag')!=ETAG:
            raise RuntimeError(f'Archive identity or range protocol mismatch: {r.status_code}, {r.headers.get("Content-Range")}, {r.headers.get("ETag")}')
        raw=r.raw.read(length+1,decode_content=False)
    if len(raw)!=length: raise RuntimeError('Truncated range')
    return raw

def fetch(out, max_headers):
    out.mkdir(parents=True,exist_ok=True);checkpoint=out/'tar-index-progress.json'
    state=json.loads(checkpoint.read_text()) if checkpoint.exists() else {'etag':ETAG,'offset':0,'members':{},'headers':0,'header_bytes_transferred':0}
    assert state['etag']==ETAG
    with requests.Session() as session:
        cache=b''; start=-1
        for _ in range(max_headers):
            if TARGETS<=state['members'].keys(): break
            pos=state['offset']
            if not start<=pos or pos+512>start+len(cache):
                start=pos;size=min(32768,SIZE-pos);cache=get(session,pos,size)
                state['header_bytes_transferred']+=size
                # Avoid burst traffic when walking remote headers; typical HTTP latency
                # already limits this to a small number of requests per second.
                time.sleep(.12)
            block=cache[pos-start:pos-start+512]
            if block==b'\0'*512: raise RuntimeError('Reached end before all fixed targets were found')
            member=tarfile.TarInfo.frombuf(block,'utf-8','strict')
            if len(member.name)>180 or member.size<0 or member.type in (tarfile.GNUTYPE_LONGNAME,tarfile.XHDTYPE,tarfile.XGLTYPE):
                raise RuntimeError(f'Unexpected extended tar member {member.name!r}; stop rather than mis-index')
            offset=pos+512; next_pos=offset+((member.size+511)//512)*512
            if next_pos>SIZE or next_pos<=pos: raise RuntimeError('Invalid tar boundary')
            if member.name in TARGETS:
                if not member.isfile() or not 0<member.size<32*1024*1024:raise RuntimeError('Unexpected target header')
                state['members'][member.name]={'offset':offset,'length':member.size}
                print('Located',member.name,member.size,flush=True)
            state['offset']=next_pos;state['headers']+=1
            if state['headers']%20==0 or member.name in TARGETS:
                save(checkpoint,state)
                if state['headers']%100==0:print('Indexed',state['headers'],'headers; found',len(state['members']),'of',len(TARGETS),flush=True)
        save(checkpoint,state)
        if not TARGETS<=state['members'].keys():
            print('Index checkpoint saved; re-run to continue',len(state['members']),'of',len(TARGETS),flush=True);return
        digest_path=out/'official-case-digests.json'
        digests=json.loads(digest_path.read_text()) if digest_path.exists() else {}
        for member in sorted(TARGETS):
            case=member.split('/')[-1].removesuffix('.nii.gz')
            name=case+('_seg' if '/labelsTr/' in member else '')+'.nii.gz'; dest=out/name
            row=state['members'][member]
            raw=dest.read_bytes() if dest.exists() and name in digests else get(session,row['offset'],row['length'])
            if name in digests and hashlib.sha256(raw).hexdigest()!=digests[name]:raise RuntimeError(f'Previously verified digest differs: {name}')
            if len(raw)!=row['length'] or raw[:2]!=b'\x1f\x8b':raise RuntimeError(f'Invalid gzip file {name}')
            dest.write_bytes(raw)
            digests[name]=hashlib.sha256(raw).hexdigest();save(digest_path,digests);print('Fetched',name,len(raw),flush=True)
        save(out/'official-case-digests.json',digests)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=pathlib.Path);p.add_argument('--max-headers',type=int,default=250);a=p.parse_args();fetch(a.output,a.max_headers)
