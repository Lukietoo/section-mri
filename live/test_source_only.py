#!/usr/bin/env python3
"""Lightweight real loopback/source-preview regression. Never starts ONNX inference."""
import argparse, base64, gzip, hashlib, http.client, json, re, tempfile, threading
from pathlib import Path
from server import Analysis, Server

def request(port, method, path, body=None, headers=None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=90)
    try:
        connection.request(method, path, body=body, headers=headers or {})
        response=connection.getresponse()
        return response.status, dict(response.getheaders()), response.read()
    finally:
        connection.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs",type=Path)
    p.add_argument("--gallery",type=Path,help="Earlier offline gallery for optional exact source layer comparison")
    a=p.parse_args()
    state=Analysis(a.inputs.resolve())
    assert "BRATS_075" in state.available
    server=Server(("127.0.0.1",0),state);port=server.server_port
    worker=threading.Thread(target=server.serve_forever);worker.start()
    try:
        code,_,body=request(port,"GET","/status")
        assert code==200 and json.loads(body)["state"]=="idle",body
        code,headers,body=request(port,"GET","/?case=BRATS_075")
        assert code==200 and headers["Cache-Control"]=="no-store"
        assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
        content=body.decode();meta=json.loads(re.search(r'id="meta"[^>]*>([^<]+)</script>',content).group(1))
        raw=gzip.decompress(base64.b64decode(re.search(r'id="payload"[^>]*>([^<]+)</script>',content).group(1)))
        n=meta["dims"][0]*meta["dims"][1]*meta["dims"][2]
        assert meta["case"]=="BRATS_075" and meta["orientation"]=="RAS"
        assert "prediction" not in meta and len(raw)==5*n
        assert hashlib.sha256(raw).hexdigest()==meta["sha256"]
        assert sum(raw[4*n:])==meta["referenceVoxelCount"]==126609
        assert "Analyze" in content and "Research MRI · local CPU inference" in content
        if a.gallery:
            gallery=a.gallery.read_text()
            gmeta=json.loads(re.search(r'id="meta-0"[^>]*>([^<]+)</script>',gallery).group(1))
            graw=gzip.decompress(base64.b64decode(re.search(r'id="payload-0"[^>]*>([^<]+)</script>',gallery).group(1)))
            assert gmeta["case"]=="BRATS_075" and gmeta["dims"]==meta["dims"]
            assert gmeta["cropOrigin"]==meta["cropOrigin"] and gmeta["cropStop"]==meta["cropStop"]
            assert raw==graw[:5*n]
            print("PASS exact source preview data equals original four MRI layers and reference annotation in offline gallery")
        print(f"PASS actual source-only HTTP render: geometry={meta['dims']} RAS, reference voxels={meta['referenceVoxelCount']}, SHA={meta['sha256']}")
        assert request(port,"GET","/live.js")[0]==200
        assert request(port,"GET","/segresnet.onnx")[0]==404
        assert request(port,"GET","/result?id="+"0"*32)[0]==404
        hdr={"Origin":server.origin,"Content-Type":"application/json"}
        assert request(port,"POST","/analyze",json.dumps({"case":"../../etc/passwd"}),hdr)[0]==400
        assert request(port,"POST","/analyze",json.dumps({"case":"BRATS_075","extra":"upload"}),hdr)[0]==400
        assert request(port,"POST","/analyze",json.dumps({"case":"BRATS_075"}),dict(hdr,Origin="https://example.invalid"))[0]==403
        assert request(port,"POST","/analyze","case=BRATS_075",dict(hdr,**{"Content-Type":"application/x-www-form-urlencoded"}))[0]==415
        assert request(port,"GET","/",headers={"Host":f"example.invalid:{port}"})[0]==403
        assert json.loads(request(port,"GET","/status")[2])["state"]=="idle"
        assert state.proc is None and state.result is None
        print("PASS allowlist, arbitrary file, cross-origin POST, wrong content-type, wrong Host and absent result; no inference started")
    finally:
        server.shutdown();server.server_close();state.close();worker.join()
    with tempfile.TemporaryDirectory(prefix="section-corrupt-sample-") as t:
        t=Path(t)
        (t/"BRATS_075.nii.gz").write_bytes(b"not pinned research bytes")
        for name in ("BRATS_075_seg.nii.gz","segresnet.onnx"):
            (t/name).symlink_to((a.inputs/name).resolve())
        try:
            Analysis(t)
        except ValueError as e:
            assert "Unexpected bytes: BRATS_075.nii.gz" in str(e)
        else:
            raise AssertionError("Corrupt sample accepted")
    print("PASS corrupt source fails closed before serving; no heavy computation performed")

if __name__=="__main__":
    main()
