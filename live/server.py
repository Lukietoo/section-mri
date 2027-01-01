#!/usr/bin/env python3
"""Section's loopback research demo: actual on-demand SegResNet CPU inference.

No clinical uploads, remote calls, arbitrary paths, or third-party services.
Run only on your own computer with the four fixed CC BY-SA research examples.
"""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
import uuid

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from build_gallery import payload, MODS, safejson, sha

CASES = ("BRATS_075", "BRATS_095", "BRATS_156", "BRATS_238")
MANIFEST = json.loads((ROOT / "evaluation-manifest.json").read_text())
EXPECTED_SHA = "5304a90200c56e269d4f072f26da43a03cf24c138c8b74a466263a2d7a8971d7"
if MANIFEST["model_sha256"] != EXPECTED_SHA:
    raise ValueError("Manifest model digest differs from the pinned model")
TEMPLATE = (ROOT / "viewer.template.html").read_text()
TIMEOUT_SECONDS = 900

def verify_case(inputs: Path, case: str, model: bool = True) -> tuple[Path, Path]:
    if case not in CASES:
        raise ValueError("Unknown research sample")
    scan, reference = (inputs / f"{case}.nii.gz", inputs / f"{case}_seg.nii.gz")
    for p in (scan, reference):
        if sha(p) != MANIFEST["sha256"][p.name]:
            raise ValueError(f"Unexpected bytes: {p.name}")
    if model and sha(inputs / "segresnet.onnx") != EXPECTED_SHA:
        raise ValueError("Unexpected model checksum")
    return scan, reference

def source_payload(inputs: Path, case: str):
    """Source-only view, with no model mask nor reference-guided initial focus."""
    scan, reference = verify_case(inputs, case, model=False)
    i, r = [nib.as_closest_canonical(nib.load(f)) for f in (scan, reference)]
    if (i.shape != (240, 240, 155, 4) or r.shape != i.shape[:3]
        or nib.aff2axcodes(i.affine) != ("R", "A", "S")
        or not np.allclose(i.affine, r.affine)
        or not np.allclose(i.header.get_zooms()[:3], [1, 1, 1])):
        raise ValueError("Unexpected reference or scan geometry")
    img, labels = i.get_fdata(dtype=np.float32), np.asanyarray(r.dataobj)
    if not np.isfinite(img).all() or (img < 0).any() or not set(np.unique(labels)) <= {0, 1, 2, 3}:
        raise ValueError("Unexpected scan or reference values")
    ref = labels > 0
    brain = (img != 0).any(axis=3)
    pts = np.argwhere(brain | ref)
    if not len(pts):
        raise ValueError("Empty research sample")
    lo, hi = np.maximum(0, pts.min(axis=0)-6), np.minimum(ref.shape, pts.max(axis=0)+7)
    crop = tuple(slice(int(a), int(b)) for a, b in zip(lo, hi))
    layers, maxima = [], []
    for seq in range(4):
        x = img[crop+(seq,)]
        positive = x[x > 0]
        if not len(positive):
            raise ValueError("Missing MRI sequence")
        hi_val = float(np.percentile(positive, 99.5))
        maxima.append(hi_val)
        layers.append(np.rint(np.clip(x/hi_val, 0, 1)*255).astype(np.uint8))
    layers.append(ref[crop].astype(np.uint8))
    raw = b"".join(x.tobytes(order="F") for x in layers)
    dims = list(layers[-1].shape)
    if len(raw) != 5 * int(np.prod(dims)) or int(layers[-1].sum()) != int(ref.sum()):
        raise ValueError("Display crop would discard annotation voxels")
    meta = dict(dims=dims, spacing=[1,1,1], focus=[n//2 for n in dims], modalities=MODS,
                case=case, orientation="RAS", cropOrigin=lo.tolist(), cropStop=hi.tolist(),
                normalizationMax=maxima, referenceVoxelCount=int(ref.sum()),
                sourceSha256=dict(image=sha(scan), reference=sha(reference)),
                sha256=hashlib.sha256(raw).hexdigest(),
                attribution=f"Medical Segmentation Decathlon Task01 BrainTumour (BraTS 2016/2017), {case}. Sample mirror: MohammadSakibHossain, pinned revision a2759f0. CC BY-SA 4.0.",
                creditNote="Source-only display derivative, cropped and normalized for viewing. Amber is the dataset annotation, not a model output.")
    return meta, base64.b64encode(gzip.compress(raw, mtime=0, compresslevel=6)).decode()

def render_result(inputs: Path, predictions: Path, case: str):
    """Verify a freshly computed mask, then reuse the original gallery packer."""
    scan, ref = verify_case(inputs, case)
    predicted = predictions / f"{case}_pred.nii.gz"
    i, r, p = [nib.as_closest_canonical(nib.load(f)) for f in (scan, ref, predicted)]
    if (i.shape != (240, 240, 155, 4) or r.shape != p.shape or p.shape != i.shape[:3]
        or not np.allclose(i.affine, r.affine) or not np.allclose(i.affine, p.affine)):
        raise ValueError("Output mask geometry does not match the source")
    rr, pp = np.asanyarray(r.dataobj), np.asanyarray(p.dataobj)
    if not set(np.unique(pp)) <= {0, 1} or not set(np.unique(rr)) <= {0, 1, 2, 3}:
        raise ValueError("Invalid output or reference labels")
    rcount, pcount = int(np.count_nonzero(rr)), int(np.count_nonzero(pp))
    intersection = int(np.count_nonzero((rr > 0) & (pp > 0)))
    dice = 2 * intersection/(rcount+pcount) if rcount+pcount else 1.0
    row = dict(pred_sha256=sha(predicted), predicted_voxels=pcount,
               reference_voxels=rcount, dice=dice)
    meta, encoded = payload(inputs, predictions, case, MANIFEST, row)
    meta["prediction"]["note"] = ("Blue mask from this newly calculated local pretrained SegResNet run; "
                                  "amber dataset annotation was not used as model input. Dice is voxel overlap "
                                  "on this research sample, not diagnostic accuracy. CC BY-SA 4.0.")
    return meta, encoded, dict(prediction_sha256=row["pred_sha256"],
                                predicted_voxels=pcount, reference_voxels=rcount,
                                intersection_voxels=intersection, dice=dice,
                                model_sha256=EXPECTED_SHA, input_sha256=sha(scan))

class AnalysisCancelled(RuntimeError):
    pass

class Analysis:
    def __init__(self, inputs: Path):
        self.inputs = inputs
        self.available = tuple(c for c in CASES if (inputs/f"{c}.nii.gz").is_file()
                               and (inputs/f"{c}_seg.nii.gz").is_file())
        if not self.available:
            raise ValueError("No licensed sample pairs found. See live/README.md.")
        if sha(inputs/"segresnet.onnx") != EXPECTED_SHA:
            raise ValueError("Unexpected model checksum")
        for case in self.available:
            verify_case(inputs, case, model=False)
        self.lock = threading.Lock()
        self.preview_lock = threading.Lock()
        self.previews = {}
        self.job = None
        self.result = None
        self.proc = None
        self.worker = None
        self.stopping = False

    def preview(self, case):
        if case not in self.available:
            raise ValueError("Sample unavailable")
        with self.preview_lock:
            # bounded to four pinned, public research samples
            if case not in self.previews:
                self.previews[case] = source_payload(self.inputs, case)
            return self.previews[case]

    def status(self):
        with self.lock:
            if not self.job:
                return {"state": "idle"}
            job = {k:v for k,v in self.job.items() if k != "start"}
            job["elapsed_s"] = round(self.job.get("elapsed_s") or time.monotonic()-self.job["start"], 1)
            return job

    def start(self, case):
        if case not in self.available:
            raise ValueError("Sample unavailable")
        with self.lock:
            if self.stopping or (self.job and self.job["state"] in ("running", "cancelling")):
                raise RuntimeError("An analysis is already running")
            run_id = uuid.uuid4().hex
            self.result = None
            self.job = dict(id=run_id, case=case, state="running", stage="Verifying pinned research assets",
                            start=time.monotonic())
            self.worker = threading.Thread(target=self._run, args=(case,run_id), daemon=True)
            self.worker.start()
            return run_id

    def cancel(self, run_id):
        with self.lock:
            if not self.job or self.job["id"] != run_id or self.job["state"] not in ("running", "cancelling"):
                raise RuntimeError("Local analysis no longer running")
            self.job.update(state="cancelling", stage="Stopping local analysis")
            proc = self.proc
            if proc and proc.poll() is None:
                try:
                    proc.terminate()
                except ProcessLookupError:
                    pass

    def _check_active(self):
        # Caller holds the lock. A cancelled job retains the active slot
        # until its child and temporary files have finished cleaning up.
        if self.job["state"] == "cancelling" or self.stopping:
            raise AnalysisCancelled("Local analysis cancelled")

    def _stage(self, message):
        with self.lock:
            self._check_active()
            self.job["stage"] = message

    def _run(self, case, run_id):
        try:
            scan, _ = verify_case(self.inputs, case)
            with tempfile.TemporaryDirectory(prefix="section-research-") as work:
                work = Path(work)
                mask = work / f"{case}_pred.nii.gz"
                self._stage("Running SegResNet on CPU")
                env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
                # This is exactly the original standalone inference code. Its only inputs
                # are the verified MRI and model weights, never the reference mask.
                with self.lock:
                    self._check_active()
                    proc = subprocess.Popen([sys.executable, str(ROOT/"run_prediction.py"),
                                             str(scan), str(self.inputs/"segresnet.onnx"), str(mask)],
                                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                            text=True, env=env)
                    self.proc = proc
                try:
                    out, _ = proc.communicate(timeout=TIMEOUT_SECONDS)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    out, _ = proc.communicate()
                    raise RuntimeError("Local CPU analysis timed out")
                finally:
                    with self.lock:
                        self.proc = None
                with self.lock:
                    self._check_active()
                print(out, flush=True)
                if proc.returncode or not mask.is_file():
                    raise RuntimeError("SegResNet did not produce a mask")
                self._stage("Checking geometry and packing the new mask")
                meta, encoded, metrics = render_result(self.inputs, work, case)
            with self.lock:
                self._check_active()
                self.result = (run_id, meta, encoded)
                self.job.update(state="complete", stage="Locally computed", metrics=metrics,
                                elapsed_s=time.monotonic()-self.job["start"])
        except Exception as exc:
            with self.lock:
                self.result = None
                cancelled = isinstance(exc, AnalysisCancelled) or self.job["state"] == "cancelling" or self.stopping
                self.job.update(state="cancelled" if cancelled else "error",
                                stage="Analysis cancelled" if cancelled else "Analysis failed. Check the local terminal, then retry.",
                                elapsed_s=time.monotonic()-self.job["start"])
            if not cancelled:
                print(f"Analysis failed for {case}: {exc}", file=sys.stderr, flush=True)

    def get_result(self, run_id):
        with self.lock:
            if not self.result or self.result[0] != run_id or self.job["state"] != "complete":
                return None
            return self.result[1:]

    def close(self):
        with self.lock:
            self.stopping = True
            proc, worker = self.proc, self.worker
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        if worker:
            worker.join(timeout=6)

def replace_once(txt, old, new):
    if txt.count(old) != 1:
        raise ValueError("Viewer template changed unexpectedly")
    return txt.replace(old,new,1)

def page(meta, encoded, available, result_id=None):
    """Render exactly the same offline scan navigator, with one small live control row."""
    txt = TEMPLATE
    txt = replace_once(txt, "Research MRI · precomputed model", "Research MRI · local CPU inference")
    txt = replace_once(txt, '<div class="kicker" id="study-id">', '<div class="kicker" id="study-id" hidden>')
    txt = replace_once(txt, "__META__", safejson(meta))
    txt = replace_once(txt, "__PAYLOAD__", encoded)
    txt = replace_once(txt, "</style>", """
.live-controls{display:flex;align-items:center;flex-wrap:wrap;gap:10px 14px;margin-bottom:18px}
.live-controls label{font-size:12px;color:var(--quiet)}.live-controls select{margin-left:7px}
#analyze{background:var(--paper);color:#161916;border-color:var(--paper)}
#analysis-status,#result-summary{font-size:12px;color:var(--quiet);margin:0;line-height:1.5}
#result-summary{margin-top:-8px;margin-bottom:16px}
@media(min-width:611px){.board{height:clamp(380px,calc(100vh - 348px),760px)}}
@media(min-width:1000px) and (max-height:820px){.board{height:clamp(310px,calc(100vh - 310px),485px)}.live-controls{margin-bottom:12px}}
@media(max-width:610px){.live-controls{gap:9px;margin-bottom:12px}#analysis-status{flex-basis:100%}}
</style>""")
    options = "".join(f'<option value="{c}"{" selected" if c == meta["case"] else ""}>{c}</option>' for c in available)
    result_line = ""
    if result_id:
        p = meta["prediction"]
        result_line = (f'<p id="result-summary">Current run: {p["predictionVoxelCount"]:,} predicted voxels · '
                       f'Dice {p["caseDice"]:.4f} (reference overlap only)</p>')
    row = f'''<section class="live-controls" aria-label="Local analysis">
<label>Research sample<select id="live-study" aria-label="Select research sample">{options}</select></label>
<button id="analyze">{"Analyze again" if result_id else "Analyze"}</button>
<button id="cancel" hidden>Cancel</button>
<p id="analysis-status" role="status" aria-live="polite">{"Locally computed" if result_id else "Ready to analyze a fixed research sample"}</p>
<a id="open-result" hidden>Open result</a>
</section>{result_line}'''
    txt = replace_once(txt, "<main>", "<main>"+row)
    txt = replace_once(txt, "</body>", f'<script src="/live.js" data-result="{result_id or ""}"></script></body>')
    if result_id:
        # Reveal the actual model result by default once the viewer verifies its payload.
        txt = replace_once(txt, "}start()}\ninit();", "}start().then(()=>{if(raw&&M.prediction)$(\'#prediction\').click()})}\ninit();")
    return txt.encode()

JS = (ROOT/"live"/"live.js").read_bytes()

class Server(ThreadingHTTPServer):
    daemon_threads = True
    def __init__(self, address, state):
        self.state = state
        super().__init__(address, Handler)
        self.origin = f"http://127.0.0.1:{self.server_port}"
        self.hosts = {f"127.0.0.1:{self.server_port}", f"localhost:{self.server_port}"}

class Handler(BaseHTTPRequestHandler):
    server_version = "SectionResearch/0.4"
    def _send(self, code, data, typ):
        if isinstance(data, str):
            data = data.encode()
        self.send_response(code)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src data: blob:; worker-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)

    def _json(self, code, value):
        self._send(code, json.dumps(value), "application/json")
    def _valid_host(self):
        if self.headers.get("Host") not in self.server.hosts:
            self._json(403, {"error":"Loopback access only"})
            return False
        return True

    def do_GET(self):
        if not self._valid_host():
            return
        u=urlsplit(self.path)
        q=parse_qs(u.query)
        state=self.server.state
        try:
            if u.path=="/status":
                return self._json(200,state.status())
            if u.path=="/live.js":
                return self._send(200,JS,"application/javascript; charset=utf-8")
            if u.path=="/":
                case = q.get("case",[state.available[0]])
                if len(case)!=1 or case[0] not in state.available:
                    return self._json(400,{"error":"Unknown research sample"})
                meta, encoded=state.preview(case[0])
                return self._send(200,page(meta,encoded,state.available),"text/html; charset=utf-8")
            if u.path=="/result":
                ids=q.get("id",[])
                if len(ids)!=1 or not re.fullmatch("[a-f0-9]{32}",ids[0]):
                    return self._json(404,{"error":"Unknown local result"})
                result=state.get_result(ids[0])
                if result is None:
                    return self._json(404,{"error":"No completed local result. Return to / to analyze."})
                return self._send(200,page(*result,state.available,ids[0]),"text/html; charset=utf-8")
            return self._json(404,{"error":"Not found"})
        except Exception as exc:
            print(f"Local viewer error: {exc}", file=sys.stderr, flush=True)
            return self._json(500,{"error":"Could not render the pinned research sample. Check the local terminal."})

    def do_POST(self):
        if not self._valid_host():
            return
        if self.path not in ("/analyze", "/cancel"):
            return self._json(404,{"error":"Not found"})
        # No cross-site requests, including forms and DNS rebinding. No upload route.
        if self.headers.get("Origin") not in {f"http://{h}" for h in self.server.hosts}:
            return self._json(403,{"error":"Use Analyze from this local viewer"})
        if self.headers.get_content_type()!="application/json":
            return self._json(415,{"error":"JSON case ID only"})
        try:
            n=int(self.headers["Content-Length"])
            if not 0<n<=128:
                return self._json(400,{"error":"JSON case ID only"})
            body=json.loads(self.rfile.read(n))
            if self.path == "/cancel":
                if not isinstance(body,dict) or set(body)!={"id"} or not isinstance(body["id"],str) or not re.fullmatch("[a-f0-9]{32}",body["id"]):
                    return self._json(400,{"error":"JSON analysis ID only"})
                try:
                    self.server.state.cancel(body["id"])
                except RuntimeError:
                    return self._json(409,{"error":"Local analysis no longer running"})
                return self._json(202,{"id":body["id"]})
            if not isinstance(body,dict) or set(body)!={"case"} or not isinstance(body["case"],str):
                return self._json(400,{"error":"JSON case ID only"})
            run_id=self.server.state.start(body["case"])
            return self._json(202,{"id":run_id})
        except RuntimeError:
            return self._json(409,{"error":"An analysis is already running"})
        except (ValueError,KeyError,TypeError):
            return self._json(400,{"error":"Unknown or invalid research sample"})

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs",type=Path,default=ROOT/"evaluation-input")
    p.add_argument("--port",type=int,default=8765)
    a=p.parse_args()
    state=Analysis(a.inputs.resolve())
    server=Server(("127.0.0.1",a.port),state)
    print(f"Section research viewer: {server.origin}  (Ctrl+C stops local server)",flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        state.close()
        server.server_close()

if __name__=="__main__":
    main()
