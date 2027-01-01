"""Build a self-contained offline page from verified display-space volumes."""
import base64, gzip, hashlib, json, pathlib, sys
D=pathlib.Path(__file__).resolve().parent
def build():
    m=json.loads((D/'data.json').read_text())
    data=(D/'packed.gz').read_bytes()
    blob=gzip.decompress(data)
    n=1
    for x in m['dims']: n*=x
    assert len(blob)==n*(1+len(m['modalities']))
    assert set(blob[-n:])=={0,1}
    assert blob[-n:][m['focus'][0]+m['dims'][0]*(m['focus'][1]+m['dims'][1]*m['focus'][2])]==1
    if (D/'prediction.json').exists():
        meta=json.loads((D/'prediction.json').read_text())
        pred=gzip.decompress((D/'predicted-mask.gz').read_bytes())
        assert len(pred)==n and set(pred)=={0,1}
        assert meta['sourcePackedSha256']==hashlib.sha256(blob).hexdigest()
        assert pred!=blob[-n:]
        assert hashlib.sha256(pred).hexdigest()==meta['predictionSha256']
        m['prediction']=meta
        blob+=pred
        data=gzip.compress(blob,compresslevel=6,mtime=0)
    m['sha256']=hashlib.sha256(blob).hexdigest()
    m.setdefault('creditNote', 'Whole annotated lesion, displayed as one region. Display-only derivative; see SOURCE for changes, source links and licensing.')
    t=(D/'viewer.template.html').read_text().replace('__META__',json.dumps(m,separators=(',',':')).replace('<','\\u003c')).replace('__PAYLOAD__', base64.b64encode(data).decode())
    (D/'Section-MRI-Viewer.html').write_text(t)
if __name__=='__main__': build()
